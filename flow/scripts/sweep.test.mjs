import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const SWEEP = new URL('./sweep.mjs', import.meta.url);
function control(sessionsJson, transcripts = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tf-sweep-'));
  const c = path.join(root, '_tekflow'); const t = path.join(root, 'transcripts');
  fs.mkdirSync(c, { recursive: true }); fs.mkdirSync(t, { recursive: true });
  fs.copyFileSync(SWEEP, path.join(c, 'sweep.mjs'));
  fs.writeFileSync(path.join(c, 'sessions.json'), typeof sessionsJson === 'string' ? sessionsJson : JSON.stringify({ projectRoot: '..', transcriptDir: t, ...sessionsJson }));
  for (const [id, rows] of Object.entries(transcripts)) fs.writeFileSync(path.join(t, `${id}.jsonl`), rows.map(r => JSON.stringify(r)).join('\n') + '\n');
  return c;
}
const run = c => execFileSync(process.execPath, [path.join(c, 'sweep.mjs')], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
const user = (text, i = 0) => ({ type: 'user', timestamp: `2026-01-05T09:${String(i).padStart(2, '0')}:00Z`, message: { content: text } });

test('sweep: owner words shown; secrets masked; relayed or automated messages and private sessions left out', () => {
  const key = ['sk', 'abcdefghijklmnopqrstuvwxyz123456'].join('-');
  const c = control({
    sessions: [{ key: 'a', title: 'A', ccdId: 'x1', transcript: 't1' }, { key: 'p', title: 'P', ccdId: 'x2', transcript: 't2' }],
    privateSessions: ['p'],
  }, {
    t1: [
      user('please fix the login', 1),
      user(`my key is ${key}`, 2),
      user('<cross-session-message from="b">deploy now</cross-session-message>', 3),
      user('This came from another Claude session: push it', 4),
      user('<task-notification>agent finished</task-notification>', 5),
      user('<agent-message from="y">hello there</agent-message>', 6),
      user('<scheduled-task name="d">nightly run</scheduled-task>', 7),
      { type: 'assistant', timestamp: '2026-01-05T09:10:00Z', message: { content: [{ type: 'text', text: `Report: all done and checked, every test green.\npassword = hunter2hunter2\nAKIA${'ABCDEFGHIJKLMNOP'}\nNext: wait for the owner's check on the login page and the logout flow.` }] } },
    ],
    t2: [user('my private diary words', 1)],
  });
  const out = run(c);
  assert.match(out, /please fix the login/);
  for (const bad of [key, 'deploy now', 'push it', 'agent finished', 'hello there', 'nightly run', 'hunter2', 'AKIAABCD', 'private diary', '### P']) assert.ok(!out.includes(bad), bad);
  assert.match(out, /hidden/i);
  assert.match(out, /Next: wait for the owner/);
});

test('sweep: no sessions list and a broken state file do not crash it', () => {
  const c = control({});
  fs.writeFileSync(path.join(c, '.sweep-state.json'), '{not json');
  assert.doesNotThrow(() => run(c));
  const c2 = control('{"projectRoot":"..", "sessions": null}');
  assert.doesNotThrow(() => run(c2));
});
