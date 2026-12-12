#!/usr/bin/env node
// Tekflow preflight: are node, python and git present? Plain message when one is missing. Never installs or downloads.
// usage: node preflight.mjs        (if this command itself fails, node is missing: install it from nodejs.org)
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const HINTS = {
  node: 'Install Node.js (LTS) from https://nodejs.org, then open a new terminal.',
  python: 'Install Python 3 from https://www.python.org (on Windows tick « Add to PATH »), then open a new terminal. Needed for [track] and the skills check.',
  git: 'Install git from https://git-scm.com, then open a new terminal. Without git, Tekflow still runs, but releases, the sweep and [track] history are limited.',
};
const defaultRun = (cmd, args) => execFileSync(cmd, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 15000 }).trim();

export function checkTools(run = defaultRun) {
  const out = [{ tool: 'node', ok: true, version: process.version, command: 'node' }];
  const tryAll = (tool, cmds) => {
    for (const [cmd, args] of cmds) {
      try { const v = run(cmd, args); if (tool !== 'python' || /Python 3/.test(v) || /\d/.test(v)) return { tool, ok: true, version: String(v).split('\n')[0], command: cmd === 'py' ? 'py -3' : cmd }; } catch {}
    }
    return { tool, ok: false, hint: HINTS[tool] };
  };
  out.push(tryAll('python', process.platform === 'win32' ? [['py', ['-3', '--version']], ['python3', ['--version']], ['python', ['--version']]] : [['python3', ['--version']], ['python', ['--version']], ['py', ['-3', '--version']]]));
  out.push(tryAll('git', [['git', ['--version']]]));
  return out;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const r = checkTools();
  for (const t of r) console.log(t.ok ? `ok   ${t.tool}: ${t.version} (run it as: ${t.command})` : `MISSING ${t.tool}: ${t.hint}`);
  console.log(r.every(t => t.ok) ? 'Preflight: everything Tekflow needs is here.' : 'Preflight: install what is missing (Tekflow never installs it for you), then run this again.');
}
