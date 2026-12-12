import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { checkPaths } from './recover-check.mjs';

test('lists missing repos and worktrees whose folder is gone; writes nothing', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tf-rec-'));
  const repo = path.join(root, 'app'); fs.mkdirSync(repo);
  const g = (...a) => execFileSync('git', ['-C', repo, ...a], { stdio: 'ignore' });
  g('init', '-q'); g('-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-q', '--allow-empty', '-m', 'x');
  const wt = path.join(root, 'wt1'); g('worktree', 'add', '-q', wt);
  fs.rmSync(wt, { recursive: true, force: true });
  const control = path.join(root, '_tekflow'); fs.mkdirSync(control);
  const sj = path.join(control, 'sessions.json');
  fs.writeFileSync(sj, JSON.stringify({ projectRoot: '..', repos: [{ name: 'app', path: 'app' }, { name: 'gone', path: 'gone' }], sessions: [] }));
  const before = fs.readFileSync(sj, 'utf8');
  const r = checkPaths(sj);
  assert.deepEqual(r.missingRepos.map(x => x.name), ['gone']);
  assert.equal(r.brokenWorktrees.length, 1);
  assert.equal(fs.readFileSync(sj, 'utf8'), before);
});
