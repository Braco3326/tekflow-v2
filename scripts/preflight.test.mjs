import test from 'node:test';
import assert from 'node:assert/strict';
import { checkTools } from './preflight.mjs';

test('all present', () => {
  const r = checkTools(() => 'x 1.2.3');
  assert.deepEqual(r.map(t => [t.tool, t.ok]), [['node', true], ['python', true], ['git', true]]);
});

test('python found through the second command, git missing gives a plain hint', () => {
  const run = (cmd, args) => { if (cmd === 'git' || (cmd === 'py')) throw new Error('nope'); return 'Python 3.12.1'; };
  const r = Object.fromEntries(checkTools(run).map(t => [t.tool, t]));
  assert.equal(r.python.ok, true);
  assert.equal(r.python.command, 'python3');
  assert.equal(r.git.ok, false);
  assert.match(r.git.hint, /git-scm\.com/);
});
