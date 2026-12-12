import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { scanProject, detectControlSystem } from './scan-project.mjs';

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'tf-scan-'));
const put = (root, rel, text = '') => { const f = path.join(root, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); };
const listing = root => { const out = []; const walk = d => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); out.push(p + ':' + (e.isFile() ? fs.statSync(p).size : 'dir')); if (e.isDirectory()) walk(p); } }; walk(root); return out.sort().join('\n'); };

test('empty folder: no control system, first use', () => {
  const r = tmp();
  assert.equal(detectControlSystem(r).kind, 'none');
  const s = scanProject(r);
  assert.equal(s.firstUse, true);
  assert.equal(s.controlSystem.kind, 'none');
});

test('a Tekflow control folder is recognised', () => {
  const r = tmp(); put(r, '_tekflow/MASTER-PROMPT.md', '# x'); put(r, 'tekflow.config.json', '{"controlDir":"_tekflow"}');
  const c = detectControlSystem(r);
  assert.equal(c.kind, 'tekflow');
  assert.equal(c.controlDir, '_tekflow');
  assert.equal(scanProject(r).firstUse, false);
});

test('an older master system is recognised (state + roles files)', () => {
  const r = tmp(); put(r, 'master/STATE.md', '# s'); put(r, 'master/ROLES.md', '# r');
  const c = detectControlSystem(r);
  assert.equal(c.kind, 'older-master');
  assert.equal(c.controlDir, 'master');
  assert.ok(c.evidence.length >= 2);
});

test('an older master prompt deeper in the tree is recognised', () => {
  const r = tmp(); put(r, 'ops/control/MASTER-PROMPT.md', '# m');
  assert.equal(detectControlSystem(r).kind, 'older-master');
});

test('scan is read-only and lists credential files by name only', () => {
  const r = tmp(); put(r, 'README.md', '# hi'); put(r, '.env', 'SECRET=abc'); put(r, 'src/a.js', 'x');
  const before = listing(r);
  const s = scanProject(r);
  assert.equal(listing(r), before);
  assert.ok(s.riskyFileNames.includes('.env'));
  assert.ok(!JSON.stringify(s).includes('SECRET=abc'));
});

test('every proposed session carries a model hint', () => {
  const r = tmp(); put(r, 'README.md', '# hi');
  for (const p of scanProject(r).proposed) assert.match(p.model, /^(strongest|balanced|fast)$/);
});
