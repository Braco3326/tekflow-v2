#!/usr/bin/env node
// Tekflow master sweep: read-only snapshot of every repo, the live site and
// the new owner messages in each controlled session since the last sweep.
// usage: node sweep.mjs [--fetch] [--full] [--session <key>]
//   --fetch    git fetch each repo first (network, read-only for the repo)
//   --full     ignore saved transcript offsets (read whole logs; slow)
//   --session  only that session key (see sessions.json)
// Writes last-sweep.md and .sweep-state.json next to this script (git-ignored). Changes nothing else.
// Safety: private sessions are never read; messages relayed from other sessions, agents, scheduled tasks and
// notifications are left out (they are not the owner); any line that looks like a secret is hidden.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
let cfg;
try { cfg = JSON.parse(fs.readFileSync(path.join(HERE, 'sessions.json'), 'utf8')); } catch (e) { console.error(`sweep: cannot read sessions.json next to this script (${e.message}). Fix or restore that file, then run again.`); process.exit(1); }
if (!cfg || typeof cfg !== 'object') cfg = {};
const SESSIONS = Array.isArray(cfg.sessions) ? cfg.sessions : [];
const SECRET_RE = /(sk-[A-Za-z0-9_-]{16,}|sk_(live|test)_[A-Za-z0-9]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|xox[abposr]-|-----BEGIN|eyJ[A-Za-z0-9_-]{15,}\.|\b(password|passwd|pwd|token|secret|api[_-]?key)\b\s*[:=]\s*\S+|[A-Za-z0-9+/_=-]{40,})/i;
const AUTOMATED_RE = /^\s*(<(cross-session-message|task-notification|agent-message|scheduled-task|command-name|command-message|command-args|local-command|bash-|user-memory|system-reminder|tool_result|function_results)|Caveat:|\[Request interrupted|This session is being continued|Base directory for this skill|\[Image)|This came from another Claude session/i;
const mask = t => String(t).split('\n').map(l => (SECRET_RE.test(l) ? '[line hidden: looks like a secret]' : l)).join('\n');
const ROOT = path.resolve(HERE, cfg.projectRoot ?? '..'); // paths in sessions.json are relative to the project root
const abs = p => path.resolve(ROOT, p);
for (const r of cfg.repos ?? []) r.path = abs(r.path);
for (const w of cfg.watch ?? []) w.repo = abs(w.repo);
if (cfg.ledger) cfg.ledger = path.resolve(HERE, cfg.ledger);
// this project's transcript folder: Claude Code names it after the project path, every non-alphanumeric character -> '-'
if (!cfg.transcriptDir) cfg.transcriptDir = path.join(process.env.CLAUDE_CONFIG_DIR ?? path.join(os.homedir(), '.claude'), 'projects', ROOT.replace(/[^A-Za-z0-9]/g, '-'));
const PRIVATE = new Set(Array.isArray(cfg.privateSessions) ? cfg.privateSessions : []);
const statePath = path.join(HERE, '.sweep-state.json');
let state = { offsets: {} };
try { if (fs.existsSync(statePath)) state = JSON.parse(fs.readFileSync(statePath, 'utf8')); } catch { console.error('sweep: .sweep-state.json was unreadable; starting from a fresh state (offsets reset).'); }
if (!state || typeof state !== 'object') state = {};
if (!state.offsets || typeof state.offsets !== 'object') state.offsets = {};
const args = process.argv.slice(2);
const FETCH = args.includes('--fetch');
const FULL = args.includes('--full');
const only = args.includes('--session') ? args[args.indexOf('--session') + 1] : null;
const out = [];
const log = (s = '') => out.push(s);

function git(repo, ...a) {
  try {
    return execFileSync('git', ['-c', 'safe.directory=*', '-C', repo, ...a], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 60000 }).trimEnd(); // keep leading spaces: porcelain status starts with them
  } catch { return null; }
}

// ---------- repos ----------
log(`# ${cfg.project ?? 'Project'} sweep ${new Date().toISOString().slice(0, 16)}Z`);
log('');
log('## Repos (branch, HEAD, vs upstream, dirty files)');
log('');
log('| Repo | Branch | HEAD | Ahead/behind upstream | Dirty | Last commit |');
log('|---|---|---|---|---|---|');
for (const r of cfg.repos ?? []) {
  if (!fs.existsSync(path.join(r.path, '.git'))) { log(`| ${r.name} | missing | | | | |`); continue; }
  if (FETCH && r.fetch !== false) git(r.path, 'fetch', '-q', '--all');
  const br = git(r.path, 'rev-parse', '--abbrev-ref', 'HEAD') ?? '?';
  const head = git(r.path, 'rev-parse', '--short', 'HEAD') ?? '?';
  const up = git(r.path, 'rev-parse', '--abbrev-ref', '@{u}');
  let ab = 'no upstream';
  if (up) {
    const c = git(r.path, 'rev-list', '--left-right', '--count', `${up}...HEAD`);
    if (c) { const [behind, ahead] = c.split(/\s+/); ab = `${up}: +${ahead} / -${behind}`; }
  }
  const dirty = (git(r.path, 'status', '--porcelain') ?? '').split('\n').filter(Boolean).length;
  const last = (git(r.path, 'log', '-1', '--format=%cs %s') ?? '').slice(0, 70).replace(/\|/g, '/');
  log(`| ${r.name} | ${br} | ${head} | ${ab} | ${dirty} | ${last} |`);
}
log('');

// ---------- out-of-role edits (ROLES.md) ----------
// Files changed in a repo (uncommitted, or committed since the last sweep,
// merges excluded) that belong to another session's area.
const ownerOf = f => (cfg.ownership ?? []).find(o => f.startsWith(o.prefix))?.owner;
log('## Out-of-role edits (see ROLES.md)');
log('');
let flagged = 0;
const since = state.lastSweep;
for (const r of cfg.repos ?? []) {
  if (!r.owner || !fs.existsSync(path.join(r.path, '.git'))) continue;
  const dirty = (git(r.path, 'status', '--porcelain') ?? '').split('\n').filter(Boolean).map(l => l.slice(3).replace(/^.* -> /, '').replace(/^"|"$/g, ''));
  const committed = since ? (git(r.path, 'log', '--no-merges', `--since=${since}`, '--name-only', '--format=', 'HEAD') ?? '').split('\n').filter(Boolean) : [];
  const hits = new Map();
  for (const [kind, files] of [['uncommitted', dirty], ['committed since last sweep', committed]]) {
    for (const f of files) {
      const o = ownerOf(f);
      if ((cfg.ignorePrefixes ?? []).some(p => f.startsWith(p))) continue;
      if (!o || o === r.owner || ['shared', 'shared-deploy'].includes(o) || ['shared', 'shared-deploy'].includes(r.owner)) continue;
      const key = `${o} | ${kind}`;
      if (!hits.has(key)) hits.set(key, []);
      hits.get(key).push(f);
    }
    for (const f of files) if ((cfg.sharedFiles ?? []).includes(f)) {
      const key = `shared file | ${kind}`;
      if (!hits.has(key)) hits.set(key, []);
      hits.get(key).push(f);
    }
  }
  for (const [key, files] of hits) {
    flagged++;
    const [o, kind] = key.split(' | ');
    log(`- **${r.name}** (owner ${r.owner}) has ${kind} changes in **${o}**'s area: ${[...new Set(files)].slice(0, 8).join(', ')}${files.length > 8 ? ' …' : ''}`);
  }
}
if (!flagged) log('None found.');
log('');

// ---------- watched refs ----------
log('## Watched refs');
log('');
for (const w of cfg.watch ?? []) {
  const v = git(w.repo, 'log', '-1', '--format=%h %cs %s', w.ref);
  log(`- **${w.label}** (${w.ref}): ${v ? v.slice(0, 110) : 'not found'}`);
  for (const a of w.mustContain ?? []) {
    const ok = git(w.repo, 'merge-base', '--is-ancestor', a.commit, w.ref) !== null;
    log(`  - contains ${a.label} (${a.commit}): ${ok ? 'yes' : '**NO**'}`);
  }
}
log('');

// ---------- version ledger ----------
if (cfg.ledger && fs.existsSync(cfg.ledger)) {
  const rows = fs.readFileSync(cfg.ledger, 'utf8').split('\n').filter(l => /^\|\s*\d/.test(l));
  log(`## Version ledger, last row\n\n${rows.at(-1) ?? '(no rows)'}\n`);
}

// ---------- sessions ----------
async function scan(file, from) {
  const owner = []; let lastAssistant = ''; let lastTs = ''; let skipped = 0;
  const size = fs.statSync(file).size;
  const start = FULL ? 0 : Math.min(from ?? 0, size);
  const rl = readline.createInterface({ input: fs.createReadStream(file, { start }), crlfDelay: Infinity });
  for await (const line of rl) {
    let o; try { o = JSON.parse(line); } catch { continue; }
    if (!o || typeof o !== 'object' || o.isSidechain || o.isMeta || o.isCompactSummary) continue;
    if (o.timestamp) lastTs = o.timestamp;
    const c = o.message?.content;
    if (o.type === 'user') {
      if (Array.isArray(c) && c.some(p => p?.type === 'tool_result')) continue;
      const texts = typeof c === 'string' ? [c] : Array.isArray(c) ? c.filter(p => p?.type === 'text').map(p => p.text) : [];
      for (let t of texts) {
        t = (t || '').replace(/<system-reminder>[\s\S]*?<\/system-reminder>/g, '').trim();
        if (!t) continue;
        if (AUTOMATED_RE.test(t)) { skipped++; continue; }
        t = mask(t);
        owner.push(`${String(o.timestamp ?? '').slice(0, 16)} ${t.length > 600 ? t.slice(0, 600) + ' […]' : t}`);
      }
    } else if (o.type === 'assistant' && Array.isArray(c)) {
      const t = c.filter(p => p?.type === 'text').map(p => p.text).join('\n').trim();
      if (t.length > 120) lastAssistant = mask(t);
    }
  }
  return { owner, lastAssistant, lastTs, size, skipped };
}

log('## Sessions: new owner messages since last sweep');
const noId = [];
log('');
for (const s of SESSIONS) {
  if (only && s.key !== only) continue;
  if (PRIVATE.has(s.key) || PRIVATE.has(s.ccdId) || PRIVATE.has(s.transcript)) continue; // private list: never read
  if (!cfg.transcriptDir || !s.transcript) { noId.push(s.title); continue; }
  const file = path.join(cfg.transcriptDir, `${s.transcript}.jsonl`);
  if (!fs.existsSync(file)) { log(`### ${s.title}\n\ntranscript not found (${s.transcript})\n`); continue; }
  const r = await scan(file, state.offsets[s.transcript]);
  state.offsets[s.transcript] = r.size;
  log(`### ${s.title} (${s.ccdId})`);
  log('');
  log(`Last activity in log: ${r.lastTs.slice(0, 16) || 'none since last sweep'}; log size ${(r.size / 1e6).toFixed(1)} MB`);
  log('');
  if (r.owner.length) { log('Owner messages:'); for (const f of r.owner) log(`- ${f.replace(/\n+/g, ' / ')}`); log(''); }
  else log('No new owner messages.\n');
  if (r.skipped) log(`(${r.skipped} relayed or automated message${r.skipped > 1 ? 's' : ''} left out: other sessions, agents, scheduled tasks, notifications.)\n`);
  if (r.lastAssistant) log(`Last session report (first 1500 chars):\n\n> ${r.lastAssistant.slice(0, 1500).replace(/\n/g, '\n> ')}\n`);
}

if (noId.length) log(`Not linked yet (no transcript id in sessions.json, normal on day one): ${noId.join(', ')}\n`);
state.lastSweep = new Date().toISOString();
fs.writeFileSync(statePath, JSON.stringify(state, null, 2));
fs.writeFileSync(path.join(HERE, 'last-sweep.md'), out.join('\n') + '\n');
console.log(out.join('\n'));
