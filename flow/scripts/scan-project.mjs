#!/usr/bin/env node
// Tekflow project scanner. READ-ONLY: lists names, counts and config keys.
// Never reads the content of credential or personal-looking files. Writes only the --out file, if given.
// usage: node scan-project.mjs <root> [--out file.json] [--depth 5]
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const MAX_FILES = 60000;
const SKIP_DIRS = new Set(['node_modules', '.git', 'dist', 'build', '.next', '.nuxt', '.svelte-kit', '.cache', 'coverage', '.venv', 'venv', '__pycache__', 'target', '.turbo', '.vercel', '.wrangler', 'Library', 'Temp', 'obj', '.idea', '.vs']);
const CRED_RE = /(^\.env(\..*)?$|credentials?.*\.json$|^credentials$|\.pem$|\.key$|\.p12$|\.pfx$|^id_(rsa|dsa|ecdsa|ed25519)(\.|$)|^\.(npmrc|netrc|pypirc|git-credentials)$|\.tfvars(\.json)?$|\.jks$|\.keystore$|^tokens?([-_.].*)?\.json$|secrets?\.(json|ya?ml|toml)$|service[-_]?account.*\.json$)/i;
const CRED_DOT_DIRS = new Set(['.aws', '.ssh', '.docker', '.kube', '.gnupg', '.azure', '.gcloud']);
const PERSONAL_RE = /^(personal|private|cv|resume|passport|identity|bank|tax|salary|journal|diary)([-_ .].*)?$/i; // whole-word start only
const PERSONAL_DIR_RE = /^(personal|private|cv|resume|journal|diary)([-_ .].*)?$/i;
const EXT_GROUPS = {
  code: ['.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.py', '.go', '.rs', '.java', '.kt', '.swift', '.cs', '.cpp', '.c', '.h', '.rb', '.php', '.dart', '.gd', '.lua', '.vue', '.svelte', '.astro'],
  web: ['.html', '.css', '.scss'],
  three_d: ['.glb', '.gltf', '.fbx', '.obj', '.blend', '.usdz', '.stl', '.dae'],
  image: ['.png', '.jpg', '.jpeg', '.webp', '.avif', '.gif', '.svg', '.psd', '.ai', '.fig'],
  audio: ['.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aif', '.aiff', '.flp', '.als', '.mid'],
  video: ['.mp4', '.mov', '.webm', '.mkv'],
  docs: ['.md', '.mdx', '.txt', '.pdf', '.docx'],
  data: ['.json', '.csv', '.yaml', '.yml', '.sql', '.xlsx'],
};
const extGroup = Object.fromEntries(Object.entries(EXT_GROUPS).flatMap(([g, xs]) => xs.map(x => [x, g])));


// ---------- existing control system (upgrade mode) ----------
const CONTROL_MARKERS = ['MASTER-PROMPT.md', 'STATE.md', 'ROLES.md', 'ACTIVE.md', 'sessions.json', 'LEDGER.md', 'owner-questions.md', 'RULES.md'];
export function detectControlSystem(root) {
  root = path.resolve(root);
  const evidence = [];
  let cfg = null;
  try { cfg = JSON.parse(fs.readFileSync(path.join(root, 'tekflow.config.json'), 'utf8')); evidence.push('tekflow.config.json'); } catch {}
  if (!cfg || typeof cfg !== 'object' || Array.isArray(cfg)) cfg = null;
  // The Tekflow system counts as installed only when the config says "flow" or a master prompt is there.
  // A config or a _tekflow folder made by [track] alone is still first use for the system.
  const flowInstalled = Array.isArray(cfg?.installed) && cfg.installed.includes('flow');
  if (cfg?.controlDir && fs.existsSync(path.resolve(root, cfg.controlDir)) && (flowInstalled || fs.existsSync(path.resolve(root, cfg.controlDir, 'MASTER-PROMPT.md')))) {
    return { kind: 'tekflow', controlDir: toRel(root, path.resolve(root, cfg.controlDir)), evidence, version: cfg.version ?? null };
  }
  if (fs.existsSync(path.join(root, '_tekflow', 'MASTER-PROMPT.md'))) return { kind: 'tekflow', controlDir: '_tekflow', evidence: [...evidence, '_tekflow/MASTER-PROMPT.md'], version: cfg?.version ?? null };
  const trackOnly = ['_tekflow/track', cfg?.controlDir && `${cfg.controlDir}/track`, cfg?.trackDir].filter(Boolean).find(t => fs.existsSync(path.resolve(root, t, 'track.config.json')));
  if (trackOnly) evidence.push(`${String(trackOnly).replace(/\\/g, '/')}/ ([track] only)`);
  // older systems: a folder holding several control files, or a master prompt anywhere (3 levels)
  let best = null;
  const visit = (dir, depth) => {
    let entries; try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    const names = entries.filter(e => e.isFile()).map(e => e.name);
    const hits = CONTROL_MARKERS.filter(m => names.includes(m));
    const subs = entries.filter(e => e.isDirectory()).map(e => e.name);
    if (subs.includes('briefs') && names.includes('sessions.json')) hits.push('briefs/');
    if (hits.length >= 2 || hits.includes('MASTER-PROMPT.md')) {
      const rel = toRel(root, dir);
      if (!best || hits.length > best.hits.length) best = { rel, hits };
    }
    if (depth >= 3) return;
    for (const s of subs) if (!SKIP_DIRS.has(s) && !s.startsWith('.') && !/^_?archived?$/i.test(s) && !PERSONAL_DIR_RE.test(s)) visit(path.join(dir, s), depth + 1);
  };
  visit(root, 0);
  if (best) return { kind: 'older-master', controlDir: best.rel, evidence: best.hits.map(h => `${best.rel}/${h}`), version: null };
  return { kind: 'none', controlDir: null, evidence, version: null };
}
const toRel = (root, p) => path.relative(root, p).split(path.sep).join('/') || '.';

// model hint per archetype: strongest for judgement roles, fast for read-only helpers
const MODEL_HINT = { master: 'strongest', 'brain-technique': 'strongest', 'brain-creative': 'strongest', security: 'strongest', lab: 'balanced', builder: 'balanced', website: 'balanced', data: 'balanced', player: 'balanced', assets: 'balanced', content: 'balanced', verify: 'fast' };

export function scanProject(rootIn, opts = {}) {
  const root = path.resolve(rootIn || '.');
  const MAX_DEPTH = opts.depth ? Number(opts.depth) : 5;
  const counts = Object.fromEntries(Object.keys(EXT_GROUPS).map(k => [k, 0]));
  const langs = {};
  const riskyNames = [];
  const personalNames = [];
  const archivedDirs = [];
  const jsPerDir = {}; const indexHtmlDirs = new Set();
  const marker = {}; // name -> [relative paths]
  const topDirs = {};
  const gitRepos = [];
  let files = 0;

  const MARKERS = ['package.json', 'pyproject.toml', 'requirements.txt', 'Cargo.toml', 'go.mod', 'pom.xml', 'build.gradle', 'pubspec.yaml', 'project.godot', 'ProjectSettings', 'wrangler.toml', 'wrangler.json', '_headers', '_redirects', 'vercel.json', 'netlify.toml', 'firebase.json', 'fly.toml', 'Dockerfile', 'docker-compose.yml', 'supabase', 'prisma', 'schema.sql', 'CLAUDE.md', 'AGENTS.md', '.claude', 'README.md', 'playwright.config.ts', 'vitest.config.ts', 'jest.config.js', 'workflows', 'ASSET_MANIFEST.json', 'manifest.json', 'astro.config.mjs', 'next.config.js', 'next.config.mjs', 'vite.config.ts', 'vite.config.js', 'remotion.config.ts', 'hyperframes.json', 'marketing', 'brand', 'content', 'social', 'docs', 'tests', 'e2e', 'Assets'];

  function rel(p) { return path.relative(root, p).split(path.sep).join('/') || '.'; }
  function addMarker(name, p) { (marker[name] ??= []).push(rel(p)); }

  function walk(dir, depth) {
    if (files > MAX_FILES) return;
    let entries; try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of entries) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) {
        if (e.name === '.git') { gitRepos.push(dir); continue; }
        if (MARKERS.includes(e.name)) addMarker(e.name, p);
        if (PERSONAL_DIR_RE.test(e.name)) { personalNames.push(rel(p) + '/'); continue; } // never descend into personal-looking folders
        if (/^_?archived?$/i.test(e.name)) { archivedDirs.push(rel(p) + '/'); continue; } // old work: noted, not counted
        if (CRED_DOT_DIRS.has(e.name)) { // never walked; only credential-looking file NAMES one level down are listed
          try { for (const f of fs.readdirSync(p, { withFileTypes: true })) if (f.isFile() && CRED_RE.test(f.name)) riskyNames.push(rel(path.join(p, f.name))); } catch {}
          continue;
        }
        if (SKIP_DIRS.has(e.name) || (e.name.startsWith('.') && e.name !== '.github' && e.name !== '.claude')) continue;
        if (depth === 0) topDirs[e.name] = 0;
        if (depth < MAX_DEPTH) walk(p, depth + 1);
      } else if (e.isFile()) {
        files++;
        const top = rel(p).split('/')[0];
        if (top in topDirs) topDirs[top]++;
        if (e.name === '.git') { gitRepos.push(dir); continue; } // worktree .git file
        if (MARKERS.includes(e.name)) addMarker(e.name, p);
        if (CRED_RE.test(e.name)) riskyNames.push(rel(p));
        else if (PERSONAL_RE.test(e.name)) personalNames.push(rel(p));
        const ext = path.extname(e.name).toLowerCase();
        if (/^index\.html?$/i.test(e.name)) indexHtmlDirs.add(dir);
        if (['.js', '.mjs', '.ts'].includes(ext)) jsPerDir[dir] = (jsPerDir[dir] ?? 0) + 1;
        const g = extGroup[ext];
        if (g) { counts[g]++; if (g === 'code') langs[ext] = (langs[ext] ?? 0) + 1; }
      }
    }
  }
  walk(root, 0);

  function git(repo, ...a) {
    try { return execFileSync('git', ['-c', 'safe.directory=*', '-C', repo, ...a], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 20000 }).trim(); } catch { return null; }
  }
  const repos = [...new Set(gitRepos)].map(r => {
    const remotes = (git(r, 'remote', '-v') ?? '').split('\n').filter(l => l.endsWith('(fetch)')).map(l => l.replace(/\s+\(fetch\)$/, '').replace(/\/\/[^@/]+@/, '//***@'));
    return {
      path: rel(r), branch: git(r, 'rev-parse', '--abbrev-ref', 'HEAD'),
      branches: Number(git(r, 'for-each-ref', '--format=x', 'refs/heads')?.split('\n').filter(Boolean).length ?? 0),
      worktrees: (git(r, 'worktree', 'list', '--porcelain') ?? '').split('\n').filter(l => l.startsWith('worktree ')).length,
      remotes, lastCommit: git(r, 'log', '-1', '--format=%cs'), dirty: (git(r, 'status', '--porcelain') ?? '').split('\n').filter(Boolean).length,
    };
  });

  // package.json dependencies (names only)
  const deps = new Set();
  for (const pj of marker['package.json'] ?? []) {
    try { const j = JSON.parse(fs.readFileSync(path.join(root, pj), 'utf8')); for (const k of ['dependencies', 'devDependencies']) Object.keys(j[k] ?? {}).forEach(d => deps.add(d)); } catch {}
  }
  for (const rq of marker['requirements.txt'] ?? []) {
    try { fs.readFileSync(path.join(root, rq), 'utf8').split('\n').forEach(l => { const n = l.trim().split(/[<>=\[ ;]/)[0]; if (n && !n.startsWith('#')) deps.add(n.toLowerCase()); }); } catch {}
  }
  const has = (...names) => names.some(n => deps.has(n) || [...deps].some(d => d.startsWith(n + '/')));
  const any = (...m) => m.some(n => marker[n]?.length);

  const frameworks = Object.entries({
    react: has('react'), next: has('next'), vue: has('vue'), svelte: has('svelte', '@sveltejs'), astro: has('astro'), three: has('three', '@react-three'),
    vite: has('vite'), electron: has('electron'), 'react-native': has('react-native', 'expo'), express: has('express', 'fastify', 'hono'),
    remotion: has('remotion', '@remotion'), phaser: has('phaser'), django: has('django'), flask: has('flask'), fastapi: has('fastapi'),
    godot: any('project.godot'), unity: any('ProjectSettings') && any('Assets'),
  }).filter(([, v]) => v).map(([k]) => k);
  const backend = Object.entries({
    supabase: has('@supabase') || any('supabase'), firebase: has('firebase', 'firebase-admin') || any('firebase.json'), prisma: has('prisma', '@prisma') || any('prisma'),
    sql: any('schema.sql') || has('sqlalchemy', 'sqlmodel', 'sqlite3', 'aiosqlite', 'alembic', 'peewee', 'tortoise-orm', 'knex', 'drizzle-orm', 'sequelize', 'typeorm', 'better-sqlite3'), mongo: has('mongoose', 'mongodb', 'pymongo', 'motor'), postgres: has('pg', 'postgres', 'psycopg2', 'psycopg2-binary', 'psycopg', 'asyncpg'), django: has('django'),
  }).filter(([, v]) => v).map(([k]) => k);
  const auth = has('@supabase', 'next-auth', '@auth', '@clerk', 'firebase', 'passport', 'lucia', 'jsonwebtoken', 'jose', 'bcrypt', 'bcryptjs', 'python-jose', 'pyjwt', 'passlib', 'authlib', 'fastapi-users', 'flask-login', 'django-allauth');
  const payments = has('stripe', '@stripe', '@paypal', '@lemonsqueezy');
  const deploy = Object.entries({
    cloudflare: any('wrangler.toml', 'wrangler.json', '_headers', '_redirects'), vercel: any('vercel.json') || has('@vercel'), netlify: any('netlify.toml'),
    firebase: any('firebase.json'), fly: any('fly.toml'), docker: any('Dockerfile', 'docker-compose.yml'), 'github-actions': any('workflows'),
  }).filter(([, v]) => v).map(([k]) => k);
  const tests = { unit: has('vitest', 'jest', 'mocha', 'pytest'), e2e: has('@playwright/test', 'playwright', 'cypress') || any('e2e'), folders: marker['tests']?.length ?? 0 };
  const claudeSetup = { claudeMd: marker['CLAUDE.md'] ?? [], dotClaude: marker['.claude'] ?? [], agentsMd: marker['AGENTS.md'] ?? [] };
  const contentFolders = ['marketing', 'brand', 'social', 'content'].flatMap(n => marker[n] ?? []);
  const plainWebApp = [...indexHtmlDirs].some(d => (jsPerDir[d] ?? 0) + Object.entries(jsPerDir).filter(([k]) => k.startsWith(d + path.sep)).reduce((n, [, v]) => n + v, 0) >= 3);
  const interactive = plainWebApp || frameworks.some(f => ['react', 'vue', 'svelte', 'three', 'electron', 'react-native', 'phaser', 'godot', 'unity', 'next'].includes(f));
  const siteLike = counts.web > 5 || frameworks.some(f => ['astro', 'next'].includes(f)) || any('_redirects', '_headers');
  const anyRemote = repos.some(r => r.remotes.length);

  // proposals with evidence
  const proposed = [
    { archetype: 'master', why: 'always: coordinates every session' },
    { archetype: 'brain-technique', why: `always: technical decisions${frameworks.length ? ` (${frameworks.join(', ')})` : ''}` },
    { archetype: 'brain-creative', why: `always: everything users see or read${siteLike || interactive ? ' (UI found)' : ''}` },
    { archetype: 'lab', why: 'always: new skills are tried here first' },
  ];
  if (counts.code > 10 || interactive) proposed.push({ archetype: 'builder', why: `${counts.code} code files; ${frameworks.join(', ') || 'no framework detected'}` });
  if (siteLike && interactive && (marker['_redirects'] || counts.web > 20)) proposed.push({ archetype: 'website', why: `public site pages next to the app (${counts.web} html/css files${deploy.length ? `, deploy: ${deploy.join(', ')}` : ''})`, confidence: 'medium' });
  if (backend.length || auth) proposed.push({ archetype: 'data', why: `backend: ${backend.join(', ') || 'auth library'}${auth ? ', accounts/auth' : ''}${payments ? ', payments' : ''}` });
  if (anyRemote || deploy.length || backend.length || payments) proposed.push({ archetype: 'security', ...(anyRemote ? { required: true } : {}), why: `${anyRemote ? 'required: a git remote exists, and rule 5 needs a Security GO before every push (or the owner chooses that the Master runs the Security checklist itself); ' : ''}` + `${anyRemote ? 'git remotes, ' : ''}${deploy.length ? `deploys (${deploy.join(', ')}), ` : ''}${backend.length ? 'database, ' : ''}${riskyNames.length ? `${riskyNames.length} credential-looking file names` : ''}`.replace(/, $/, '') });
  if (interactive) proposed.push({ archetype: 'player', why: `interactive product (${[...frameworks.filter(f => f !== 'vite'), ...(plainWebApp ? ['plain HTML+JS app'] : [])].join(', ')})` });
  if (counts.three_d > 5 || counts.image > 300 || counts.audio > 50) proposed.push({ archetype: 'assets', why: `${counts.three_d} 3D, ${counts.image} image, ${counts.audio} audio files` });
  if (counts.three_d > 20) proposed.push({ archetype: 'verify', why: 'many 3D assets: the owner may want a quick check page', confidence: 'low' });
  if (contentFolders.length || counts.video > 5) proposed.push({ archetype: 'content', why: `${contentFolders.length ? `content folders: ${contentFolders.slice(0, 4).join(', ')}` : ''}${counts.video ? ` ${counts.video} videos` : ''}`.trim() });


  for (const p of proposed) p.model = MODEL_HINT[p.archetype] ?? 'balanced';
  const controlSystem = detectControlSystem(root);
  return {
    scannedAt: new Date().toISOString(), root, filesSeen: files, truncated: files > MAX_FILES,
    firstUse: controlSystem.kind === 'none', controlSystem,
    topDirs, counts, codeLanguages: langs, frameworks, backend, auth, payments, deploy, tests, repos,
    claudeSetup, readmes: (marker['README.md'] ?? []).slice(0, 10), contentFolders,
    archivedDirs, riskyFileNames: riskyNames.slice(0, 50), personalLookingNames: personalNames.slice(0, 50),
    proposed,
  };
}

function main() {
  const args = process.argv.slice(2);
  const opts = {}; const pos = [];
  for (let i = 0; i < args.length; i++) { if (args[i].startsWith('--')) opts[args[i].slice(2)] = args[++i]; else pos.push(args[i]); }
  const result = scanProject(pos[0] || '.', opts);
  const { root, files = result.filesSeen, topDirs, counts, frameworks, backend, auth, payments, deploy, tests, repos, claudeSetup, proposed } = result;
  const riskyNames = result.riskyFileNames, personalNames = result.personalLookingNames, archivedDirs = result.archivedDirs;
  const outFile = opts.out ?? null;
  const lines = [];
  lines.push(`Tekflow scan of ${root} (${files}${result.truncated ? '+' : ''} files, read-only)`);
  lines.push(`Top folders: ${Object.entries(topDirs).sort((a, b) => b[1] - a[1]).slice(0, 15).map(([k, v]) => `${k}(${v})`).join(' ') || '-'}`);
  lines.push(`Files: ${Object.entries(counts).filter(([, v]) => v).map(([k, v]) => `${k} ${v}`).join(', ')}`);
  lines.push(`Frameworks: ${frameworks.join(', ') || '-'} | Backend: ${backend.join(', ') || '-'} | Auth: ${auth} | Payments: ${payments}`);
  lines.push(`Deploy: ${deploy.join(', ') || '-'} | Tests: unit ${tests.unit}, e2e ${tests.e2e}`);
  lines.push(`Repos: ${repos.map(r => `${r.path} [${r.branch}, ${r.branches} branches, ${r.worktrees} worktrees, ${r.dirty} dirty, remote ${r.remotes.length ? r.remotes.map(x => x.split(/\s+/)[1]).join(' ') : 'none'}]`).join(' ; ') || 'none'}`);
  lines.push(`Claude setup: CLAUDE.md ${claudeSetup.claudeMd.length}, .claude ${claudeSetup.dotClaude.length}`);
  if (riskyNames.length) lines.push(`Credential-looking names (NOT opened): ${riskyNames.slice(0, 10).join(', ')}${riskyNames.length > 10 ? ' …' : ''}`);
  if (archivedDirs.length) lines.push(`Archive folders (skipped): ${archivedDirs.slice(0, 10).join(', ')}`);
  if (personalNames.length) lines.push(`Personal-looking names (NOT opened): ${personalNames.length}`);
  const c = result.controlSystem;
  lines.push(`Control system: ${c.kind}${c.controlDir ? ` at ${c.controlDir}` : ''}${c.kind === 'older-master' ? ' (upgrade mode: propose only missing pieces)' : ''}${result.firstUse ? ' (first use)' : ''}`);
  lines.push('Proposed sessions (a first guess from file names: confirm with the README before proposing):');
  for (const p of proposed) lines.push(`  - ${p.archetype}${p.required ? ' [required]' : ''}: ${p.why}${p.confidence ? ` [${p.confidence}]` : ''} (model: ${p.model})`);
  console.log(lines.join('\n'));
  if (outFile) { fs.writeFileSync(outFile, JSON.stringify(result, null, 2)); console.log(`\nJSON: ${outFile}`); }
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) main();
