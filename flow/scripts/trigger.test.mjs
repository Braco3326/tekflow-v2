import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pick, askOf } from '../templates/hooks/skills-triggering/trigger.mjs';

const cards = JSON.parse(fs.readFileSync(new URL('../templates/hooks/skills-triggering/cards.json', import.meta.url), 'utf8'));
const p = (t, n = 'builder') => pick(t, cards.cards[n], cards.max).map(x => x.skill.replace('superpowers:', ''));

test('a bug suggests debugging', () => assert.equal(p('there is a bug in the login')[0], 'systematic-debugging'));
test('limits do not trigger', () => assert.deepEqual(p('Pause now. No push, no deploy, do not fix the login.'), []));
test('nothing matching inserts nothing', () => assert.deepEqual(p('thank you'), []));
test('two at most', () => assert.ok(p('bug: fix it, implement the page, verify, architecture').length <= 2));
test('[no skill] and slash commands insert nothing', () => { assert.deepEqual(p('[no skill] bug'), []); assert.deepEqual(p('/superpowers:brainstorming bug'), []); });
test('an asked skill wins', () => assert.deepEqual(p('[Skill: expert-council] fix the bug'), ['expert-council']));
test('system blocks are not the ask', () => assert.equal(askOf('<system-reminder>bug</system-reminder>hello').includes('bug'), false));
test('every rule is a valid pattern', () => { for (const r of Object.values(cards.cards).flat()) new RegExp(r.when); });

test('the hook prints a suggestion for a known role and stays silent when OFF', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'tf-trig-'));
  for (const f of ['trigger.mjs', 'cards.json']) fs.copyFileSync(new URL(`../templates/hooks/skills-triggering/${f}`, import.meta.url), path.join(d, f));
  const run = () => execFileSync(process.execPath, [path.join(d, 'trigger.mjs')], { input: JSON.stringify({ session_id: 'x', prompt: 'there is a bug' }), env: { ...process.env, TEKFLOW_ROLE: 'builder' }, encoding: 'utf8' });
  assert.match(JSON.parse(run()).hookSpecificOutput.additionalContext, /systematic-debugging/);
  assert.ok(!fs.readFileSync(path.join(d, 'usage.csv'), 'utf8').includes('there is a bug'));
  fs.writeFileSync(path.join(d, 'OFF'), '');
  assert.equal(run(), '');
});

function hookDir() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tf-trig-'));
  const d = path.join(root, '_tekflow', 'hooks', 'skills-triggering'); fs.mkdirSync(d, { recursive: true });
  for (const f of ['trigger.mjs', 'cards.json']) fs.copyFileSync(new URL(`../templates/hooks/skills-triggering/${f}`, import.meta.url), path.join(d, f));
  return { root, d };
}
const fire = (d, id, prompt, env = {}) => { const e = { ...process.env, ...env }; delete e.TEKFLOW_ROLE; return execFileSync(process.execPath, [path.join(d, 'trigger.mjs')], { input: JSON.stringify({ session_id: id, prompt }), env: { ...e, ...env }, encoding: 'utf8' }); };

test('without a session mapping it still suggests (default card)', () => {
  const { d } = hookDir();
  assert.match(fire(d, 'unknown-session', 'there is a bug in the form'), /systematic-debugging/);
});

test('private sessions from sessions.json are never touched', () => {
  const { root, d } = hookDir();
  fs.writeFileSync(path.join(root, '_tekflow', 'sessions.json'), JSON.stringify({ sessions: [{ key: 'me', ccdId: 'ccd-9', transcript: 'tr-9' }], privateSessions: ['me'] }));
  assert.equal(fire(d, 'tr-9', 'there is a bug'), '');
  assert.equal(fire(d, 'ccd-9', 'there is a bug'), '');
  assert.match(fire(d, 'other', 'there is a bug'), /systematic-debugging/);
});
