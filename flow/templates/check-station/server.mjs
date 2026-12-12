#!/usr/bin/env node
// Owner check station (Tekflow). A local page where the owner judges finished work stage by stage.
// Local only: binds 127.0.0.1, no packages, no network. Writes only verdicts/<id>.json and TO-DO.md.
// usage: node server.mjs [--port 5320] [--summary]
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WORDS = ['ok', 'change', 'unsure'];
const readJson = (f, fb) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return fb; } };

export function saveVerdict(dir, v, config) {
  if (!v || !/^[a-z0-9][a-z0-9-]{0,80}$/.test(String(v.id))) throw new Error('bad id: lowercase letters, digits and dashes only');
  const stages = {};
  for (const [stage, s] of Object.entries(v.stages ?? {})) {
    if (!config.stages.includes(stage)) throw new Error(`unknown stage "${stage}"`);
    if (!WORDS.includes(s?.verdict)) throw new Error(`unknown verdict "${s?.verdict}" (use ${WORDS.join(', ')})`);
    stages[stage] = { verdict: s.verdict, ...(s.note ? { note: String(s.note).slice(0, 2000) } : {}) };
  }
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${v.id}.json`);
  const old = readJson(file, null);
  const rec = {
    id: v.id, label: String(v.label ?? v.id).slice(0, 200), date: new Date().toISOString(), round: old ? (old.round ?? 1) + 1 : 1, by: 'owner (check station)',
    stages, ...(v.note ? { note: String(v.note).slice(0, 4000) } : {}),
    history: old ? [...(old.history ?? []), { date: old.date, round: old.round, stages: old.stages, note: old.note }] : [],
  };
  fs.writeFileSync(file, JSON.stringify(rec, null, 2) + '\n');
  return file;
}

export function loadVerdicts(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter(f => f.endsWith('.json')).map(f => readJson(path.join(dir, f), null)).filter(Boolean).sort((a, b) => String(a.date).localeCompare(String(b.date)));
}

const isOk = (v, config) => config.stages.every(s => v.stages?.[s]?.verdict === 'ok');
const toChange = v => Object.values(v.stages ?? {}).some(s => s.verdict === 'change');
export const validated = (verdicts, config) => verdicts.filter(v => isOk(v, config)).map(v => v.id);

export function summarize(verdicts, config, criteria = { criteria: [] }) {
  const change = verdicts.filter(toChange);
  const out = [`# To do after the owner's checks`, '', `Rebuilt ${new Date().toISOString().slice(0, 16)}Z from verdicts/. **${change.length} to change**, ${validated(verdicts, config).length} validated (every stage OK). The builder's work list: oldest first.`, ''];
  for (const v of change) {
    out.push(`## ${v.label} (\`${v.id}\`, round ${v.round}, ${String(v.date).slice(0, 10)})`);
    for (const [stage, s] of Object.entries(v.stages)) if (s.verdict !== 'ok') out.push(`- **${stage}:** ${s.verdict}${s.note ? `: ${s.note}` : ''}`);
    if (v.note) out.push(`- **General note:** ${v.note}`);
    out.push('');
  }
  const crit = criteria.criteria ?? [];
  if (crit.length) { out.push('## Standing criteria (check these on every first build)'); for (const c of crit) out.push(`- **${c.id}:** ${c.text}`); out.push(''); }
  out.push(`## Validated`, validated(verdicts, config).map(id => `- ${id}`).join('\n') || '- none yet', '');
  return out.join('\n');
}

function rebuild() {
  const config = readJson(path.join(HERE, 'config.json'), { stages: [] });
  const md = summarize(loadVerdicts(path.join(HERE, 'verdicts')), config, readJson(path.join(HERE, 'criteria.json'), { criteria: [] }));
  fs.writeFileSync(path.join(HERE, 'TO-DO.md'), md);
  return md;
}

function serve(port) {
  const server = http.createServer((req, res) => {
    const send = (code, type, body) => { res.writeHead(code, { 'content-type': type, 'cache-control': 'no-store' }); res.end(body); };
    try {
      if (req.method === 'GET' && (req.url === '/' || req.url === '/index.html')) return send(200, 'text/html; charset=utf-8', fs.readFileSync(path.join(HERE, 'index.html')));
      if (req.method === 'GET' && req.url === '/api/state') {
        const config = readJson(path.join(HERE, 'config.json'), {});
        return send(200, 'application/json', JSON.stringify({ config, items: readJson(path.join(HERE, 'items.json'), { items: [] }).items, criteria: readJson(path.join(HERE, 'criteria.json'), { criteria: [] }).criteria, verdicts: loadVerdicts(path.join(HERE, 'verdicts')) }));
      }
      if (req.method === 'POST' && req.url === '/api/verdict') {
        let body = ''; req.on('data', c => { body += c; if (body.length > 1e6) req.destroy(); });
        req.on('end', () => {
          try { saveVerdict(path.join(HERE, 'verdicts'), JSON.parse(body), readJson(path.join(HERE, 'config.json'), { stages: [] })); rebuild(); send(200, 'application/json', '{"saved":true}'); }
          catch (e) { send(400, 'application/json', JSON.stringify({ error: e.message })); }
        });
        return;
      }
      send(404, 'text/plain', 'not found');
    } catch (e) { send(500, 'text/plain', e.message); }
  });
  server.listen(port, '127.0.0.1', () => console.log(`Check station: http://127.0.0.1:${port} (close this window to stop)`));
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const a = process.argv.slice(2);
  if (a.includes('--summary')) console.log(rebuild());
  else serve(Number(a[a.indexOf('--port') + 1]) || readJson(path.join(HERE, 'config.json'), {}).port || 5320);
}
