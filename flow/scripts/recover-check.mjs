#!/usr/bin/env node
// Tekflow recovery check (after a crash, a drive move or a machine move). READ-ONLY: changes nothing.
// Lists repos from sessions.json that are missing, git worktrees whose folder is gone, and session
// transcripts that cannot be found. The Master then fixes each one with the owner's yes.
// usage: node recover-check.mjs [path/to/sessions.json]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const git = (cwd, ...a) => { try { return execFileSync('git', ['-c', 'safe.directory=*', '-C', cwd, ...a], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }); } catch { return null; } };
export const transcriptDirFor = root => path.join(process.env.CLAUDE_CONFIG_DIR ?? path.join(os.homedir(), '.claude'), 'projects', path.resolve(root).replace(/[^A-Za-z0-9]/g, '-'));

export function checkPaths(sessionsPath) {
  const cfg = JSON.parse(fs.readFileSync(sessionsPath, 'utf8'));
  const root = path.resolve(path.dirname(sessionsPath), cfg.projectRoot ?? '..');
  const missingRepos = [], brokenWorktrees = [], missingTranscripts = [];
  for (const r of cfg.repos ?? []) {
    const p = path.resolve(root, r.path);
    if (!fs.existsSync(p)) { missingRepos.push({ name: r.name, path: r.path }); continue; }
    const list = git(p, 'worktree', 'list', '--porcelain') ?? '';
    for (const block of list.split(/\n\n+/)) {
      const wt = block.match(/^worktree (.+)$/m)?.[1];
      if (wt && !fs.existsSync(wt)) brokenWorktrees.push({ repo: r.name, worktree: wt, fix: `git -C "${r.path}" worktree repair  (or prune it, only with the owner's yes)` });
    }
  }
  const tdir = cfg.transcriptDir || transcriptDirFor(root);
  for (const s of cfg.sessions ?? []) if (s.transcript && !fs.existsSync(path.join(tdir, `${s.transcript}.jsonl`))) missingTranscripts.push({ key: s.key, transcript: s.transcript });
  return { root, missingRepos, brokenWorktrees, missingTranscripts };
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const r = checkPaths(path.resolve(process.argv[2] ?? path.join(HERE, 'sessions.json')));
  const n = r.missingRepos.length + r.brokenWorktrees.length + r.missingTranscripts.length;
  console.log(n ? `Recovery check: ${n} thing(s) to repair (read-only, nothing changed).` : 'Recovery check: every repo, worktree and transcript was found.');
  for (const m of r.missingRepos) console.log(`- repo missing: ${m.name} (${m.path}): fix its path in sessions.json or restore it`);
  for (const w of r.brokenWorktrees) console.log(`- worktree folder gone: ${w.worktree} -> ${w.fix}`);
  for (const t of r.missingTranscripts) console.log(`- transcript not found for ${t.key}: the session was moved or recreated; write its new id in sessions.json`);
}
