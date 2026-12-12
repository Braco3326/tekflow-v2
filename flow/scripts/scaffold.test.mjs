import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { build } from './scaffold.mjs';

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'tf-scaf-'));
const put = (f, text) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); };
const plan = (root, extra = {}) => ({
  project: 'Demo', prefix: 'Demo', root, controlDir: path.join(root, '_tekflow'),
  ownerLang: 'English', copyLang: 'English', maxWorkers: 2,
  sessions: [
    { key: 'master', archetype: 'master' }, { key: 'brain', archetype: 'brain-technique' },
    { key: 'creative', archetype: 'brain-creative' }, { key: 'lab', archetype: 'lab' },
    { key: 'builder', archetype: 'builder', name: 'Build-Up', role: 'App', paths: ['src'] },
  ],
  projectRules: ['Every price comes from the supplier sheet.'],
  ...extra,
});
const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);

test('fresh project: control folder, config, pointer, day files, handoff, check station', () => {
  const r = tmp(); const res = build(plan(r));
  const C = path.join(r, '_tekflow');
  for (const f of ['MASTER-PROMPT.md', 'RULES.md', 'ROLES.md', 'STATE.md', 'ACTIVE.md', 'LEDGER.md', 'owner-questions.md', 'sessions.json', 'sweep.mjs',
    'handoffs/_TEMPLATE.md', 'check-station/server.mjs', 'check-station/index.html', 'check-station/config.json', 'check-station/criteria.json', 'check-station/items.json',
    'hooks/skills-triggering/trigger.mjs', 'hooks/pre-commit'])
    assert.ok(fs.existsSync(path.join(C, f)), f);
  assert.ok(fs.readdirSync(path.join(C, 'owner-questions')).some(f => /^\d{4}-\d\d-\d\d\.md$/.test(f)));
  assert.ok(fs.readdirSync(path.join(C, 'rulings')).some(f => /^\d{4}-\d\d-\d\d\.md$/.test(f)));
  const cfg = JSON.parse(fs.readFileSync(path.join(r, 'tekflow.config.json'), 'utf8'));
  assert.equal(cfg.controlDir, '_tekflow');
  assert.equal(cfg.version, fs.readFileSync(new URL('../../VERSION', import.meta.url), 'utf8').trim());
  assert.ok(fs.readFileSync(path.join(r, 'CLAUDE.md'), 'utf8').includes('_tekflow/RULES.md'));
  const s = JSON.parse(fs.readFileSync(path.join(C, 'sessions.json'), 'utf8'));
  assert.deepEqual(s.privateSessions, []);
  assert.ok(s.sessions.every(x => /^(strongest|balanced|fast)$/.test(x.model)));
  assert.equal(res.conflicts.length, 0);
});

test('rules: version 2.0, project rules numbered after the last base rule', () => {
  const r = tmp(); build(plan(r));
  const rules = fs.readFileSync(path.join(r, '_tekflow', 'RULES.md'), 'utf8');
  assert.match(rules, /rules version 2\.0/);
  assert.match(rules, /\n29\. Every price comes from the supplier sheet\./);
});

test('master prompt names track, tekeco in a new session, modes, private list, handoffs, recovery, memory routine', () => {
  const r = tmp(); build(plan(r));
  const m = fs.readFileSync(path.join(r, '_tekflow', 'MASTER-PROMPT.md'), 'utf8');
  for (const w of ['[track]', 'tekeco', 'NEW session', 'Auto stopped', 'Current mode', 'privateSessions', 'handoff', 'drive move', 'one memory file', '[Checked]', 'model'])
    assert.ok(m.includes(w), w);
});

test('no placeholder left in any written file', () => {
  const r = tmp(); build(plan(r));
  for (const f of walk(r)) if (/\.(md|json|mjs|html)$/.test(f)) assert.ok(!/\{\{[A-Z_]+\}\}/.test(fs.readFileSync(f, 'utf8')), f);
});

test('existing owner files are never overwritten: *.tekflow-new instead', () => {
  const r = tmp();
  put(path.join(r, 'CLAUDE.md'), '# my own notes\n');
  put(path.join(r, '.claude', 'agents', 'demo-implementer.md'), 'mine\n');
  put(path.join(r, '_tekflow', 'MASTER-PROMPT.md'), 'old master\n');
  const res = build(plan(r));
  assert.equal(fs.readFileSync(path.join(r, 'CLAUDE.md'), 'utf8'), '# my own notes\n');
  assert.equal(fs.readFileSync(path.join(r, '.claude', 'agents', 'demo-implementer.md'), 'utf8'), 'mine\n');
  assert.equal(fs.readFileSync(path.join(r, '_tekflow', 'MASTER-PROMPT.md'), 'utf8'), 'old master\n');
  for (const f of ['CLAUDE.md', '.claude/agents/demo-implementer.md', '_tekflow/MASTER-PROMPT.md']) assert.ok(fs.existsSync(path.join(r, f + '.tekflow-new')), f);
  assert.ok(res.conflicts.length >= 3);
});

test('a second run changes nothing', () => {
  const r = tmp(); build(plan(r)); const res = build(plan(r));
  assert.equal(res.written.length, 0); assert.equal(res.conflicts.length, 0);
});

test('dry run writes nothing', () => {
  const r = tmp(); const res = build(plan(r), { dry: true });
  assert.ok(res.written.length > 10);
  assert.deepEqual(fs.readdirSync(r), []);
});

test('invalid plan is refused with readable errors', () => {
  assert.throws(() => build({ project: 'x', prefix: 'bad prefix', root: tmp(), controlDir: 'x', sessions: [] }), /prefix|master/);
});
