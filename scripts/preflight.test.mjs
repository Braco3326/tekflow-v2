import test from 'node:test';
import assert from 'node:assert/strict';
import { checkTools, summary } from './preflight.mjs';

test('all present', () => {
  const r = checkTools(cmd => (cmd === 'git' ? 'git version 2.40' : 'Python 3.12.1'));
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

test('python older than 3.8 is not enough', () => {
  const run = (cmd) => { if (cmd === 'git') return 'git version 2.40'; return 'Python 3.7.9'; };
  const r = Object.fromEntries(checkTools(run).map(t => [t.tool, t]));
  assert.equal(r.python.ok, false);
  assert.match(r.python.hint, /3\.8/);
});

test('a "python" that is Python 2 is skipped for the next command', () => {
  const run = (cmd) => { if (cmd === 'python3' || cmd === 'py') throw new Error('no'); if (cmd === 'python') return 'Python 2.7.18'; return 'git version 2'; };
  assert.equal(Object.fromEntries(checkTools(run).map(t => [t.tool, t])).python.ok, false);
});

test('the summary names the python command to use', () => {
  const r = checkTools(cmd => (cmd === 'py' ? 'Python 3.12.1' : cmd === 'git' ? 'git version 2' : (() => { throw new Error('no'); })()), 'win32');
  assert.equal(r.find(t => t.tool === 'python').command, 'py -3');
  assert.match(summary(r), /Python command: py -3/);
});
