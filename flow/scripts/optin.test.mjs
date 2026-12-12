import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, execSync } from 'node:child_process';
import { addConnectorDenies, installPreCommit, installSkillsTriggering } from './optin.mjs';

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'tf-opt-'));
const git = (cwd, ...a) => execFileSync('git', ['-C', cwd, ...a], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
const gitTry = (cwd, ...a) => { try { git(cwd, ...a); return true; } catch { return false; } };

test('connector denies: nothing written without yes', () => {
  const r = tmp(); const res = addConnectorDenies(r, ['abc'], { home: tmp() });
  assert.equal(res.wrote, false);
  assert.ok(!fs.existsSync(path.join(r, '.claude', 'settings.json')));
});

test('connector denies merge into PROJECT settings, keep existing rules, no duplicates, backup made', () => {
  const r = tmp(); const f = path.join(r, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, JSON.stringify({ permissions: { deny: ['Bash(rm:*)', 'mcp__abc'] }, model: 'x' }));
  const res = addConnectorDenies(r, ['abc', 'mcp__def'], { yes: true, home: tmp() });
  const s = JSON.parse(fs.readFileSync(f, 'utf8'));
  assert.deepEqual(s.permissions.deny, ['Bash(rm:*)', 'mcp__abc', 'mcp__def']);
  assert.equal(s.model, 'x');
  assert.deepEqual(res.added, ['mcp__def']);
  assert.ok(fs.existsSync(f + '.before-tekflow'));
});

test('connector denies refuse the user-level settings file (never account-wide)', () => {
  const home = tmp();
  assert.throws(() => addConnectorDenies(home, ['abc'], { yes: true, home }), /user-level|account/);
});

test('pre-commit: installed on yes, refuses machine paths, accepts relative paths', () => {
  const r = tmp(); git(r, 'init', '-q'); git(r, 'config', 'user.email', 't@t'); git(r, 'config', 'user.name', 't');
  const res = installPreCommit(r, { yes: true });
  assert.equal(res.wrote, true);
  fs.writeFileSync(path.join(r, 'ok.txt'), 'see docs/readme.md and ./src/a.js\n');
  git(r, 'add', 'ok.txt');
  assert.equal(gitTry(r, 'commit', '-qm', 'ok'), true);
  fs.writeFileSync(path.join(r, 'bad.txt'), `path = "${['C:', 'Users', 'someone', 'proj'].join('\\')}"\n`); // built from pieces so this file passes the check
  git(r, 'add', 'bad.txt');
  assert.equal(gitTry(r, 'commit', '-qm', 'bad'), false);
  fs.writeFileSync(path.join(r, 'bad.txt'), `path = ${['', 'home', 'someone', 'proj'].join('/')}\n`);
  git(r, 'add', 'bad.txt');
  assert.equal(gitTry(r, 'commit', '-qm', 'bad2'), false);
});

test('pre-commit: an existing hook is kept, the new one goes next to it', () => {
  const r = tmp(); git(r, 'init', '-q');
  const hooks = path.join(r, '.git', 'hooks'); fs.writeFileSync(path.join(hooks, 'pre-commit'), '#!/bin/sh\nexit 0\n');
  const res = installPreCommit(r, { yes: true });
  assert.equal(fs.readFileSync(path.join(hooks, 'pre-commit'), 'utf8'), '#!/bin/sh\nexit 0\n');
  assert.ok(fs.existsSync(path.join(hooks, 'pre-commit.tekflow-new')));
  assert.equal(res.kept, true);
});

test('pre-commit: a folder without git gets a plain refusal', () => {
  assert.throws(() => installPreCommit(tmp(), { yes: true }), /not a git repository/);
});

test('skills triggering: hook added to project settings once, other hooks kept', () => {
  const r = tmp(); const f = path.join(r, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, JSON.stringify({ hooks: { Stop: [{ hooks: [{ type: 'command', command: 'echo hi' }] }] } }));
  assert.equal(installSkillsTriggering(r, '_tekflow').wrote, false);
  installSkillsTriggering(r, '_tekflow', { yes: true });
  installSkillsTriggering(r, '_tekflow', { yes: true });
  const s = JSON.parse(fs.readFileSync(f, 'utf8'));
  assert.equal(s.hooks.Stop.length, 1);
  assert.equal(s.hooks.UserPromptSubmit.length, 1);
  assert.match(s.hooks.UserPromptSubmit[0].hooks[0].command, /_tekflow\/hooks\/skills-triggering\/trigger\.mjs/);
});

test('the whole skill folder passes its own commit check (it can be committed inside a project)', () => {
  const r = tmp(); git(r, 'init', '-q'); git(r, 'config', 'user.email', 't@t'); git(r, 'config', 'user.name', 't');
  const skill = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..', '..');
  fs.cpSync(skill, path.join(r, '.claude', 'skills', 'tekflow'), { recursive: true, filter: s => !s.includes(`${path.sep}__pycache__`) });
  installPreCommit(r, { yes: true });
  git(r, 'add', '.claude');
  assert.equal(gitTry(r, 'commit', '-qm', 'add the skill'), true);
});

test('pre-commit: the user-name check is literal, needs a home-folder context and a real name', () => {
  const r = tmp(); git(r, 'init', '-q'); git(r, 'config', 'user.email', 't@t'); git(r, 'config', 'user.name', 't');
  installPreCommit(r, { yes: true });
  const commit = (file, text, uname) => {
    fs.writeFileSync(path.join(r, file), text); git(r, 'add', file);
    try { execFileSync('git', ['-C', r, 'commit', '-qm', file], { stdio: 'ignore', env: { ...process.env, USERNAME: uname, USER: uname } }); return true; } catch { return false; }
  };
  assert.equal(commit('a.txt', 'see src/axb/file.js\n', 'a.b'), true); // "." is not a wildcard
  assert.equal(commit('b.txt', 'see docs/t/x.md\n', 't'), true); // too short to be checked
  assert.equal(commit('c.txt', 'see lib/someone/x.md\n', 'someone'), true); // not a home folder
  assert.equal(commit('d.txt', `at ${['', 'Users', 'someone', 'proj'].join('/')}\n`, 'someone'), false); // a macOS home folder
});

test('pre-commit: core.hooksPath inside the repo is used; outside it is refused', () => {
  const r = tmp(); git(r, 'init', '-q'); git(r, 'config', 'core.hooksPath', '.githooks');
  const res = installPreCommit(r, { yes: true });
  assert.ok(fs.existsSync(path.join(r, '.githooks', 'pre-commit')));
  assert.match(res.message, /hooksPath/);
  const r2 = tmp(); git(r2, 'init', '-q'); git(r2, 'config', 'core.hooksPath', tmp());
  assert.throws(() => installPreCommit(r2, { yes: true }), /hooksPath/);
});

test('skills triggering: the hook command runs from any shell (no Git Bash needed)', () => {
  const r = tmp(); const c = path.join(r, '_tekflow', 'hooks', 'skills-triggering');
  fs.mkdirSync(c, { recursive: true });
  for (const f of ['trigger.mjs', 'cards.json']) fs.copyFileSync(new URL(`../templates/hooks/skills-triggering/${f}`, import.meta.url), path.join(c, f));
  installSkillsTriggering(r, '_tekflow', { yes: true });
  const cmd = JSON.parse(fs.readFileSync(path.join(r, '.claude', 'settings.json'), 'utf8')).hooks.UserPromptSubmit[0].hooks[0].command;
  assert.ok(!cmd.includes('$CLAUDE_PROJECT_DIR'));
  const out = execSync(cmd, { cwd: tmp(), input: JSON.stringify({ session_id: 's1', prompt: 'there is a bug' }), env: { ...process.env, CLAUDE_PROJECT_DIR: r, TEKFLOW_ROLE: 'builder' }, encoding: 'utf8' });
  assert.match(out, /systematic-debugging/);
});
