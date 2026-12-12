import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { summarize, saveVerdict, validated, loadVerdicts } from '../templates/check-station/server.mjs';

const cfg = { stages: ['Looks right', 'Works right'] };
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'tf-cs-'));

test('a verdict is saved, a second one becomes round 2 with history', () => {
  const d = tmp();
  saveVerdict(d, { id: 'item-1', label: 'Item 1', stages: { 'Looks right': { verdict: 'change', note: 'logo too small' } } }, cfg);
  const f = saveVerdict(d, { id: 'item-1', label: 'Item 1', stages: { 'Looks right': { verdict: 'ok' } } }, cfg);
  const v = JSON.parse(fs.readFileSync(f, 'utf8'));
  assert.equal(v.round, 2);
  assert.equal(v.history.length, 1);
  assert.equal(v.history[0].stages['Looks right'].note, 'logo too small');
});

test('bad ids, unknown stages and unknown verdict words are refused', () => {
  const d = tmp();
  assert.throws(() => saveVerdict(d, { id: '../x', stages: {} }, cfg), /id/);
  assert.throws(() => saveVerdict(d, { id: 'a', stages: { Other: { verdict: 'ok' } } }, cfg), /stage/);
  assert.throws(() => saveVerdict(d, { id: 'a', stages: { 'Looks right': { verdict: 'maybe' } } }, cfg), /verdict/);
});

test('summary lists only items to change, with the notes, and the validated list', () => {
  const d = tmp();
  saveVerdict(d, { id: 'a', label: 'A', stages: { 'Looks right': { verdict: 'ok' }, 'Works right': { verdict: 'ok' } } }, cfg);
  saveVerdict(d, { id: 'b', label: 'B', note: 'general', stages: { 'Looks right': { verdict: 'change', note: 'colour off' } } }, cfg);
  const vs = loadVerdicts(d);
  const md = summarize(vs, cfg, { criteria: [{ id: 'C1', text: 'Labels readable at arm length' }] });
  assert.match(md, /\*\*1 to change\*\*/);
  assert.match(md, /B[\s\S]*colour off/);
  assert.ok(!/## A\b/.test(md));
  assert.match(md, /C1/);
  assert.deepEqual(validated(vs, cfg), ['a']);
});
