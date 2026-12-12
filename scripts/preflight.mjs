#!/usr/bin/env node
// Tekflow preflight: are node, python (3.8 or newer) and git present? Plain message when one is missing, and the exact
// python command to use on this machine. Never installs or downloads.
// usage: node preflight.mjs        (if this command itself fails, node is missing: install it from nodejs.org)
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const HINTS = {
  node: 'Install Node.js (LTS) from https://nodejs.org, then open a new terminal.',
  python: 'Install Python 3.8 or newer from https://www.python.org (on Windows tick « Add to PATH »), then open a new terminal. Needed for [track] and the skills check.',
  git: 'Install git from https://git-scm.com, then open a new terminal. Without git, Tekflow still runs, but releases, the sweep and [track] history are limited.',
};
const defaultRun = (cmd, args) => execFileSync(cmd, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 15000 }).trim();
const pyOk = v => { const m = /Python (\d+)\.(\d+)/.exec(String(v)); return !!m && (Number(m[1]) > 3 || (Number(m[1]) === 3 && Number(m[2]) >= 8)); };

export function checkTools(run = defaultRun, platform = process.platform) {
  const out = [{ tool: 'node', ok: true, version: process.version, command: 'node' }];
  const tryAll = (tool, cmds) => {
    const tooOld = [];
    for (const [cmd, args] of cmds) {
      let v; try { v = String(run(cmd, args)).split('\n')[0]; } catch { continue; }
      if (tool === 'python' && !pyOk(v)) { tooOld.push(`${cmd}: ${v}`); continue; }
      return { tool, ok: true, version: v, command: cmd === 'py' ? 'py -3' : cmd };
    }
    return { tool, ok: false, hint: HINTS[tool] + (tooOld.length ? ` (found only: ${tooOld.join('; ')})` : '') };
  };
  out.push(tryAll('python', platform === 'win32' ? [['py', ['-3', '--version']], ['python3', ['--version']], ['python', ['--version']]] : [['python3', ['--version']], ['python', ['--version']], ['py', ['-3', '--version']]]));
  out.push(tryAll('git', [['git', ['--version']]]));
  return out;
}

export function summary(r) {
  const lines = r.map(t => (t.ok ? `ok   ${t.tool}: ${t.version} (run it as: ${t.command})` : `MISSING ${t.tool}: ${t.hint}`));
  const py = r.find(t => t.tool === 'python');
  if (py?.ok) lines.push(`Python command: ${py.command}  (use it wherever the guides write python3)`);
  lines.push(r.every(t => t.ok) ? 'Preflight: everything Tekflow needs is here.' : 'Preflight: install what is missing (Tekflow never installs it for you), then run this again.');
  return lines.join('\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) console.log(summary(checkTools()));
