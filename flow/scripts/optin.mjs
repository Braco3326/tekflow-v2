#!/usr/bin/env node
// Tekflow opt-in installers. Each one is offered to the owner with its reason and runs only with --yes,
// given after the owner's own yes in chat. Without --yes it only says what it would do. Never overwrites:
// settings files are merged (backup kept), an existing git hook is left and the new one written next to it.
// usage:
//   node optin.mjs connectors        --project <root> --ids <id,id,...> [--yes]   deny unused connectors in THIS project only
//   node optin.mjs pre-commit        --project <root> [--yes]                     refuse commits that add machine paths
//   node optin.mjs skills-triggering --project <root> --control <control dir, relative> [--yes]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TEMPLATES = path.resolve(HERE, '..', 'templates');
const same = (a, b) => path.resolve(a).toLowerCase() === path.resolve(b).toLowerCase();
const readJson = f => (fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {});
function writeJson(f, obj) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  if (fs.existsSync(f) && !fs.existsSync(f + '.before-tekflow')) fs.copyFileSync(f, f + '.before-tekflow');
  fs.writeFileSync(f, JSON.stringify(obj, null, 2) + '\n');
}
function projectSettings(projectRoot, home) {
  const f = path.join(path.resolve(projectRoot), '.claude', 'settings.json');
  if (same(f, path.join(home ?? os.homedir(), '.claude', 'settings.json'))) throw new Error('Refused: that is the user-level (account-wide) settings file. Tekflow writes project settings only.');
  return f;
}

export function addConnectorDenies(projectRoot, ids, { yes = false, home } = {}) {
  const file = projectSettings(projectRoot, home);
  const rules = [...new Set((ids ?? []).map(String).map(s => s.trim()).filter(Boolean).map(s => (s.startsWith('mcp__') ? s : `mcp__${s}`)))];
  if (!rules.length) throw new Error('No connector ids given.');
  if (rules.some(r => !/^mcp__[\w.-]+$/.test(r))) throw new Error('A connector id holds characters that are not allowed.');
  const s = readJson(file);
  const deny = s.permissions?.deny ?? [];
  const added = rules.filter(r => !deny.includes(r));
  if (!yes) return { file, wrote: false, added, message: `Would add ${added.length} deny rule(s) to ${file}: ${added.join(', ') || 'none'}. Run again with --yes after the owner's yes.` };
  if (added.length) writeJson(file, { ...s, permissions: { ...(s.permissions ?? {}), deny: [...deny, ...added] } });
  return { file, wrote: added.length > 0, added, message: `Added ${added.length} deny rule(s) to ${file}. They apply to new sessions in this project only. To use a connector again, remove its line.` };
}

export function installPreCommit(repoRoot, { yes = false } = {}) {
  let hooksDir;
  try { hooksDir = execFileSync('git', ['-C', repoRoot, 'rev-parse', '--git-path', 'hooks'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); }
  catch { throw new Error(`${repoRoot} is not a git repository: the commit check needs git.`); }
  hooksDir = path.resolve(repoRoot, hooksDir);
  // core.hooksPath: git runs hooks from there, not from .git/hooks. Inside this repository: write there.
  // Outside it (a folder shared by other repositories): refuse, so other projects are not changed.
  const gitq = (...a) => { try { return execFileSync('git', ['-C', repoRoot, ...a], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); } catch { return ''; } };
  const hooksPath = gitq('config', '--get', 'core.hooksPath');
  if (hooksPath) {
    const top = path.resolve(gitq('rev-parse', '--show-toplevel') || repoRoot);
    const gitDir = path.resolve(repoRoot, gitq('rev-parse', '--git-common-dir') || '.git');
    const inside = d => { const r = path.relative(d, hooksDir); return r === '' || (!r.startsWith('..') && !path.isAbsolute(r)); };
    if (!inside(top) && !inside(gitDir)) throw new Error(`core.hooksPath points outside this repository (${hooksDir}): a hook there would run for other repositories too, so Tekflow will not write it. Add the lines of ${path.join(TEMPLATES, 'hooks', 'pre-commit')} to that hook yourself, or remove core.hooksPath for this repository.`);
  }
  const target = path.join(hooksDir, 'pre-commit');
  const kept = fs.existsSync(target);
  const file = kept ? target + '.tekflow-new' : target;
  if (!yes) return { file, wrote: false, kept, message: `Would write ${file}${kept ? ' (your own pre-commit hook stays; merge them by hand)' : ''}. Run again with --yes after the owner's yes.` };
  fs.mkdirSync(hooksDir, { recursive: true });
  fs.copyFileSync(path.join(TEMPLATES, 'hooks', 'pre-commit'), file);
  try { fs.chmodSync(file, 0o755); } catch {}
  const where = hooksPath ? ` (this repository's core.hooksPath folder)` : '';
  return { file, wrote: true, kept, message: kept ? `You already had a pre-commit hook; it was left alone. The Tekflow check is at ${file}${where}: add its lines to yours.` : `Installed ${file}${where}. Commits that add a machine path are now refused (all worktrees of this repository).` };
}

// The hook command is run by Claude Code through the system shell: on Windows that may be cmd.exe or PowerShell,
// where "$CLAUDE_PROJECT_DIR" is not expanded. So node itself finds the project folder (CLAUDE_PROJECT_DIR, else the
// working directory) and loads the hook: no Git Bash needed, same command on every system.
export function hookCommand(rel) {
  return `node -e "const p=require('path'),u=require('url');import(u.pathToFileURL(p.join(process.env.CLAUDE_PROJECT_DIR||process.cwd(),'${rel}/hooks/skills-triggering/trigger.mjs')).href).then(m=>m.run()).catch(()=>{})"`;
}

export function installSkillsTriggering(projectRoot, controlDir, { yes = false, home } = {}) {
  const file = projectSettings(projectRoot, home);
  const rel = String(controlDir).replace(/\\/g, '/').replace(/\/$/, '');
  if (path.isAbsolute(rel) || rel.includes('..')) throw new Error('Give the control folder relative to the project root (for example _tekflow).');
  if (!/^[\w. /-]+$/.test(rel)) throw new Error('The control folder name may hold only letters, digits, spaces, dots, dashes, underscores and slashes.');
  const command = hookCommand(rel);
  const s = readJson(file);
  const list = s.hooks?.UserPromptSubmit ?? [];
  const present = list.some(g => (g.hooks ?? []).some(h => String(h.command).includes('skills-triggering/trigger.mjs')));
  if (!yes) return { file, wrote: false, message: present ? 'Already on.' : `Would add a UserPromptSubmit hook to ${file}: ${command}. Run again with --yes after the owner's yes.` };
  if (present) return { file, wrote: false, message: 'Already on: nothing changed.' };
  writeJson(file, { ...s, hooks: { ...(s.hooks ?? {}), UserPromptSubmit: [...list, { hooks: [{ type: 'command', command, timeout: 5 }] }] } });
  return { file, wrote: true, message: `On for new sessions. Off at once: create ${rel}/hooks/skills-triggering/OFF. Undo: node ${rel}/hooks/skills-triggering/undo.mjs` };
}

function main() {
  const [what, ...a] = process.argv.slice(2);
  const opt = k => (a.includes(`--${k}`) ? a[a.indexOf(`--${k}`) + 1] : undefined);
  const yes = a.includes('--yes');
  const project = path.resolve(opt('project') ?? '.');
  try {
    let r;
    if (what === 'connectors') r = addConnectorDenies(project, (opt('ids') ?? '').split(','), { yes });
    else if (what === 'pre-commit') r = installPreCommit(project, { yes });
    else if (what === 'skills-triggering') r = installSkillsTriggering(project, opt('control') ?? '_tekflow', { yes });
    else { console.error('usage: node optin.mjs connectors|pre-commit|skills-triggering --project <root> [...] [--yes]'); process.exit(1); }
    console.log(r.message);
  } catch (e) { console.error(e.message); process.exit(1); }
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) main();
