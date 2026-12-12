#!/usr/bin/env node
// Tekflow scaffolder: writes the control folder, role cards, start prompts, agents and the
// project pointer files from templates/ and an APPROVED plan.json. Never overwrites: if a file
// exists with different content it writes <file>.tekflow-new next to it.
// usage: node scaffold.mjs <plan.json> [--dry-run]
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const FLOW = path.resolve(HERE, '..');
const SKILL = path.resolve(FLOW, '..');
const T = p => fs.readFileSync(path.join(FLOW, 'templates', p), 'utf8');
const VERSION = (() => { try { return fs.readFileSync(path.join(SKILL, 'VERSION'), 'utf8').trim(); } catch { return 'unknown'; } })();
const BASE_RULES = 28; // last number of RULES-BLOCK.md (rules version 2.0)
const MODEL_HINT = { master: 'strongest', 'brain-technique': 'strongest', 'brain-creative': 'strongest', security: 'strongest', verify: 'fast' };

function hasRemote(root) {
  try { return execFileSync('git', ['-c', 'safe.directory=*', '-C', path.resolve(root), 'remote'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 20000 }).trim() !== ''; } catch { return false; }
}

// The tekeco start line, copied word for word from tekeco/START-LINE.md (one source for both files).
function tekecoStartLine() {
  const line = fs.readFileSync(path.join(SKILL, 'tekeco', 'START-LINE.md'), 'utf8').split(/\r?\n/).find(l => l.startsWith('> '));
  if (!line) throw new Error('tekeco/START-LINE.md has no start line (a line starting with "> ")');
  return line.slice(2).trim();
}

// Taste rules are owner choices (asked at install, default on). Numbers stay stable when one is off.
function ownerChoiceRules(choices = {}, CONTROL) {
  const on = k => choices[k] !== false;
  return {
    RULE_14: on('noVersionInProduct')
      ? `No version number shown in the product. Every release gets a row in \`${CONTROL}/LEDGER.md\`.`
      : `Every release gets a row in \`${CONTROL}/LEDGER.md\`. (Owner choice: a version number may be shown in the product.)`,
    RULE_19_CREDITS: on('noCreditLines') ? ' No co-author, vendor or model credit lines in commits or public files.' : '',
    RULE_20: on('quietAudio') ? 'Mute audio before opening anything that plays sound. Never play audio aloud.' : 'Not used here (owner choice: no rule on audio).',
  };
}

export function validate(plan) {
  const errors = [];
  for (const k of ['project', 'prefix', 'root', 'controlDir', 'sessions']) if (!plan[k]) errors.push(`plan.${k} is missing`);
  if (plan.prefix && !/^[A-Za-z0-9]+$/.test(plan.prefix)) errors.push(`prefix "${plan.prefix}" must be letters and digits only (no spaces)`);
  const arche = JSON.parse(T('roles/archetypes.json'));
  const agentKinds = JSON.parse(T('agents/agents.json'));
  const keys = new Set();
  for (const s of plan.sessions ?? []) {
    if (!s.key || !/^[a-z0-9-]+$/.test(s.key)) errors.push(`session key "${s.key}" must be lowercase letters, digits, dashes`);
    if (keys.has(s.key)) errors.push(`duplicate session key ${s.key}`); keys.add(s.key);
    if (!arche[s.archetype]) errors.push(`session ${s.key}: unknown archetype "${s.archetype}" (known: ${Object.keys(arche).join(', ')})`);
    for (const a of s.agents ?? []) if (!agentKinds[a]) errors.push(`session ${s.key}: unknown agent kind "${a}"`);
  }
  for (const must of ['master', 'brain-technique', 'brain-creative', 'lab']) if (!(plan.sessions ?? []).some(s => s.archetype === must)) errors.push(`plan has no ${must} session (always required)`);
  if ((plan.sessions ?? []).length > 12) errors.push('more than 12 sessions: merge some areas');
  for (const o of plan.ownership ?? []) if (o.owner && !keys.has(o.owner) && !['shared', 'shared-deploy'].includes(o.owner)) errors.push(`ownership prefix ${o.prefix}: owner "${o.owner}" is not a session key`);
  // rule 5 needs a Security GO before every push: once the project has a git remote, a Security session is required,
  // unless the owner chose that the Master runs the Security checklist itself (plan.securityByMaster).
  if (plan.root && !(plan.sessions ?? []).some(s => s.archetype === 'security') && !plan.securityByMaster && hasRemote(plan.root))
    errors.push('the project has a git remote, so pushes need a Security GO (rule 5): add a Security session, or set "securityByMaster": true so the Master runs the Security checklist itself');
  return errors;
}

export function build(plan, { dry = false } = {}) {
  const errors = validate(plan);
  if (errors.length) throw new Error('Plan errors:\n- ' + errors.join('\n- '));
  const arche = JSON.parse(T('roles/archetypes.json'));
  const agentKinds = JSON.parse(T('agents/agents.json'));
  const root = path.resolve(plan.root);
  const controlAbs = path.resolve(root, plan.controlDir);
  const agentsAbs = path.resolve(root, plan.agentsDir ?? path.join('.claude', 'agents'));
  const fwd = p => String(p).replace(/\\/g, '/');
  const rel = p => fwd(path.relative(root, p)) || '.';
  const CONTROL = rel(controlAbs); // paths written in files are project-relative (no machine paths)
  const AGENTS = rel(agentsAbs);
  const P = plan.prefix;
  const pl = P.toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const DATE = plan.date ?? new Date().toISOString().slice(0, 10);
  const projectRules = (plan.projectRules ?? []).map((r, i) => `${BASE_RULES + 1 + i}. ${r}`).join('\n');
  const onHold = (plan.onHold ?? []).length ? plan.onHold.map(h => `- ${h}`).join('\n') : '- none';
  const V = {
    PROJECT: plan.project, PREFIX: P, ROOT: '.', CONTROL_DIR: CONTROL, AGENTS_DIR: AGENTS, DATE, VERSION,
    OWNER_LANG: plan.ownerLang ?? 'English', COPY_LANG: plan.copyLang ?? plan.ownerLang ?? 'English', MAX_WORKERS: String(plan.maxWorkers ?? 2),
    LIVE_URL: plan.live?.url ?? 'TODO(owner): live URL', LIVE_REF: plan.live?.ref ?? 'TODO(owner): production branch',
    SHARED_FILES: (plan.sharedFiles ?? []).map(f => `\`${f}\``).join(', ') || 'none yet', PROJECT_RULES: projectRules, ON_HOLD: onHold,
    SKILL_DIR: '.claude/skills/tekflow', TEKECO_START_LINE: tekecoStartLine(),
    ...ownerChoiceRules(plan.ownerChoices, CONTROL),
  };
  const fill = (s, extra = {}) => s.replace(/\{\{([A-Z0-9_]+)\}\}/g, (m, k) => (k in extra ? extra[k] : k in V ? V[k] : m));
  V.RULES_BLOCK = fill(T('control/RULES-BLOCK.md')).trimEnd();

  const S = plan.sessions.map((s, i) => {
    const a = arche[s.archetype];
    const name = fill(s.name ?? a.name), emoji = s.emoji ?? a.emoji, role = s.role ?? a.role;
    return {
      ...s, a, i, name, emoji, role, title: `${emoji} ${name} [${role}]`,
      job: fill(s.job ?? a.job), owns: (s.owns ?? a.owns).map(x => fill(x)),
      never: [...a.never.filter(n => !(plan.ownerChoices?.noVersionInProduct === false && /version number/.test(n))), ...(s.notJob ?? []).map(x => `work on ${x} (another owner's area)`)],
      agents: s.agents ?? a.agents, skills: s.skills ?? [], folder: s.folder ?? a.folder, paths: (s.paths ?? []).map(p => path.isAbsolute(p) ? rel(p) : fwd(p)),
      owns2: s.archetype === 'builder' ? ['adds rows to the shared `LEDGER.md` in the control folder (the only control file it writes)'] : [],
      firstTask: (s.firstTask ?? a.firstTask).map(x => fill(x)), area: s.area ?? a.routing,
      model: s.model ?? MODEL_HINT[s.archetype] ?? 'balanced',
    };
  });
  const agentName = kind => `${pl}-${kind}`;
  const sec = S.find(s => s.archetype === 'security');
  V.SECURITY_GATE = sec
    ? `Security gate: ${sec.title} gives GO, GO with notes or NO-GO for each push or deploy range (rule 5).`
    : `Security gate: there is no Security session. Before every push or deploy you run the Security checklist yourself (\`${V.SKILL_DIR}/flow/templates/roles/security.extra.md\`, « The gate before push and deploy ») on that exact range, and you say « Security check by the Master (no Security session) » with the result. Once the project has a git remote, propose adding a Security session (\`/tekflow add security\`).`;

  // ---------- writer ----------
  const written = [], conflicts = [], same = [], merged = [];
  const noDate = t => t.replace(/\d{4}-\d{2}-\d{2}/g, 'DATE');
  function put(file, content) {
    file = path.resolve(file);
    if (fs.existsSync(file)) {
      if (noDate(fs.readFileSync(file, 'utf8')) === noDate(content)) { same.push(file); return; }
      const alt = file + '.tekflow-new';
      if (fs.existsSync(alt) && noDate(fs.readFileSync(alt, 'utf8')) === noDate(content)) { same.push(alt); return; }
      file = alt; conflicts.push(file);
    } else written.push(file);
    if (dry) return;
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, content);
  }
  const C = (...p) => path.join(controlAbs, ...p);

  // tekflow.config.json is merged, never set aside: [track] or an earlier Tekflow may have written it.
  // If [track] already has data in another folder, the config points [track] at it (trackDir) so nothing is lost
  // and [track] reads this control folder's owner questions, ledger and rulings from now on.
  function writeConfig() {
    const file = path.join(root, 'tekflow.config.json');
    let old = null;
    if (fs.existsSync(file)) { try { old = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { old = undefined; } }
    if (old === undefined || (old !== null && (typeof old !== 'object' || Array.isArray(old)))) {
      put(file, JSON.stringify({ tool: 'tekflow', version: VERSION, controlDir: CONTROL, installed: ['flow'], installedOn: DATE }, null, 2) + '\n'); // unreadable: new version next to it
      return;
    }
    old = old ?? {};
    const trackCandidates = [old.trackDir, old.controlDir && `${fwd(old.controlDir).replace(/\/$/, '')}/track`, '_tekflow/track'].filter(Boolean);
    const trackHere = trackCandidates.find(t => !path.isAbsolute(t) && !t.split('/').includes('..') && fs.existsSync(path.join(root, t, 'track.config.json')));
    const installed = [...new Set([...(Array.isArray(old.installed) ? old.installed : []), ...(trackHere ? ['track'] : []), 'flow'])];
    const next = { ...old, tool: 'tekflow', version: VERSION, controlDir: CONTROL, installed, installedOn: old.installedOn ?? DATE };
    if (trackHere && trackHere !== `${CONTROL}/track`) next.trackDir = trackHere; else delete next.trackDir;
    const text = JSON.stringify(next, null, 2) + '\n';
    if (fs.existsSync(file) && fs.readFileSync(file, 'utf8') === text) { same.push(file); return; }
    (fs.existsSync(file) ? merged : written).push(file);
    if (!dry) fs.writeFileSync(file, text);
  }
  const bullets = xs => xs.length ? xs.map(x => `- ${x}`).join('\n') : '- none yet';
  const dayFileExists = dir => fs.existsSync(C(dir)) && fs.readdirSync(C(dir)).some(f => /^\d{4}-\d\d-\d\d\.md$/.test(f));

  // ---------- master-level tables ----------
  const sessionsTable = ['| Session | Key | Area | Suggested model | Session id |', '|---|---|---|---|---|',
    ...S.map(s => `| ${s.title} | \`${s.key}\` | ${s.area} | ${s.model} | TODO (sessions.json) |`)].join('\n');
  const rolesSections = S.map((s, n) => [
    `## ${n + 1}. ${s.title}`,
    `**Job:** ${s.job}`,
    `**Owns:**\n${bullets(s.owns)}`,
    s.paths.length ? `**Paths:** ${s.paths.map(p => `\`${p}\``).join(', ')}` : '',
    `**Never:**\n${bullets(s.never)}`,
    `**Helpers:** ${s.agents.map(agentName).join(', ')}`,
    `**Suggested model:** ${s.model} (trial-and-revert, see the protocols)`,
  ].filter(Boolean).join('\n\n')).join('\n\n');
  const routing = S.filter(s => s.archetype !== 'master').map(s => `| ${s.area} | ${s.title} |`).join('\n');
  const stateAreas = S.filter(s => s.archetype !== 'master').map(s => `### ${s.title}\n- TODO(master): state of this area. [not checked yet]`).join('\n\n');
  const activeRows = S.filter(s => ['builder', 'website', 'data', 'assets', 'content', 'verify'].includes(s.archetype)).map(s => `| ${s.area} | ${s.title} | ${s.paths.map(p => `\`${p}\``).join(', ') || 'TODO(master)'} | — |`).join('\n') || '| TODO(master) | | | |';
  const ledgerOwner = S.find(s => s.archetype === 'builder')?.title ?? S.find(s => s.archetype === 'website')?.title ?? 'the release owner';
  Object.assign(V, { SESSIONS_TABLE: sessionsTable, ROLES_SECTIONS: rolesSections, ROUTING_TABLE: routing, STATE_AREAS: stateAreas, ACTIVE_ROWS: activeRows, LEDGER_OWNER: ledgerOwner });

  // ---------- project pointer files ----------
  writeConfig();
  put(path.join(root, 'CLAUDE.md'), fill(T('root/CLAUDE.md')));

  // ---------- control files ----------
  const masterPrompt = fill(T('control/MASTER-PROMPT.md'));
  put(C('MASTER-PROMPT.md'), masterPrompt);
  put(C('RULES.md'), `# Shared rules\n\n${V.RULES_BLOCK}\n`);
  put(C('.gitignore'), 'last-sweep.md\n.sweep-state.json\ncheck-station/verdicts/img/\n');
  for (const f of ['STATE.md', 'ROLES.md', 'ACTIVE.md', 'LEDGER.md', 'owner-questions.md']) put(C(f), fill(T(`control/${f}`)));
  put(C('briefs', '_TEMPLATE.md'), fill(T('control/brief.md')));
  put(C('handoffs', '_TEMPLATE.md'), fill(T('control/handoff.md')));
  if (!dayFileExists('owner-questions')) put(C('owner-questions', `${DATE}.md`), fill(T('control/owner-questions-day.md')));
  if (!dayFileExists('rulings')) put(C('rulings', `${DATE}.md`), fill(T('control/rulings-day.md')));
  put(C('_ARCHIVE', 'README.md'), fill(T('archive/README.md')));
  put(C('_ARCHIVE', 'ARCHIVE-INDEX.md'), fill(T('archive/ARCHIVE-INDEX.md')));
  put(C('lab', 'SKILLS-CATALOG.md'), fill(T('lab/SKILLS-CATALOG.md')));
  put(C('lab', 'trial.md'), fill(T('lab/trial.md')));
  put(C('lab', 'trials', '.keep'), '');
  put(C('brain', 'technique', 'RULINGS.md'), fill(T('brain/RULINGS.md')));
  put(C('brain', 'creative', 'creative-compass.md'), fill(T('brain/creative-compass.md')));
  put(C('HOW-IT-WORKS.md'), fill(fs.readFileSync(path.join(FLOW, 'guide', 'HOW-IT-WORKS.md'), 'utf8').replace(/<Prefix>/g, P)));
  put(C('sweep.mjs'), fs.readFileSync(path.join(HERE, 'sweep.mjs'), 'utf8'));
  put(C('recover-check.mjs'), fs.readFileSync(path.join(HERE, 'recover-check.mjs'), 'utf8'));
  // owner check station and the opt-in hooks (copied, NOT switched on: optin.mjs does that on the owner's yes)
  for (const f of ['server.mjs', 'index.html', 'criteria.json', 'items.json', 'README.md']) put(C('check-station', f), fill(T(`check-station/${f}`)));
  const csConfig = JSON.parse(T('check-station/config.json'));
  csConfig.title = `${plan.project} check station`; // written as JSON, so any project name stays valid
  put(C('check-station', 'config.json'), JSON.stringify(csConfig, null, 2) + '\n');
  put(C('check-station', 'verdicts', '.keep'), '');
  put(C('hooks', 'pre-commit'), T('hooks/pre-commit'));
  for (const f of ['trigger.mjs', 'undo.mjs', 'cards.json', 'README.md']) put(C('hooks', 'skills-triggering', f), fill(T(`hooks/skills-triggering/${f}`)));
  put(C('sessions.json'), JSON.stringify({
    project: plan.project,
    projectRoot: fwd(path.relative(controlAbs, root)) || '.',
    transcriptDir: plan.transcriptDir ?? '',
    ledger: 'LEDGER.md',
    sessions: S.map(s => ({ key: s.key, title: s.title, ccdId: '', transcript: '', area: s.area, model: s.model })),
    privateSessions: [],
    notControlled: [],
    repos: (plan.repos ?? []).map(r => ({ ...r, path: path.isAbsolute(r.path) ? rel(r.path) : fwd(r.path) })),
    watch: plan.live?.repo && plan.live?.ref ? [{ label: 'LIVE (production ref)', repo: path.isAbsolute(plan.live.repo) ? rel(plan.live.repo) : fwd(plan.live.repo), ref: plan.live.ref }] : [],
    ownership: plan.ownership ?? [],
    ignorePrefixes: [`${CONTROL}/`, '.claude/'],
    sharedFiles: plan.sharedFiles ?? [],
  }, null, 2) + '\n');
  for (const s of S) if (s.folder && !['lab', 'brain/technique', 'brain/creative'].includes(s.folder)) put(C(...s.folder.split('/'), '.keep'), '');

  // ---------- role cards + start prompts ----------
  for (const s of S) {
    const extraFile = path.join(FLOW, 'templates', 'roles', `${s.archetype}.extra.md`);
    const extra = fs.existsSync(extraFile) ? fill(fs.readFileSync(extraFile, 'utf8')) : '';
    const num = String(s.i).padStart(2, '0');
    const card = fill(T('roles/_card.md'), {
      EMOJI: s.emoji, NAME: s.name, ROLE: s.role, KEY: s.key, JOB: s.job, MODEL: s.model,
      OWNS: bullets([...s.owns, ...s.owns2, ...s.paths.map(p => `path: \`${p}\``)]), NEVER: bullets(s.never),
      AGENTS: bullets(s.agents.map(k => `\`${agentName(k)}\`: ${agentKinds[k].desc}`)),
      SKILLS: bullets(s.skills), FOLDER: s.archetype === 'master' ? `\`${CONTROL}/\` (all control files except the rows of \`LEDGER.md\`, which the release owner adds)` : bullets([...(s.folder ? [`\`${CONTROL}/${s.folder}/\``] : []), ...s.paths.map(p => `\`${p}\``), ...(s.archetype === 'builder' ? [`new rows in \`${CONTROL}/LEDGER.md\``] : [])].concat(!s.folder && !s.paths.length ? ['TODO(owner): your working paths'] : [])),
      START_FILE: `${CONTROL}/start-prompts/${num}-${s.key}.md`,
      EXTRA: extra, FIRST_TASK: s.firstTask.map((t, n) => `${n + 1}. ${t}`).join('\n'),
    });
    put(C('roles', `${s.key}.md`), card);
    if (s.archetype === 'master') { put(C('start-prompts', `${num}-${s.key}.md`), masterPrompt); continue; }
    put(C('start-prompts', `${num}-${s.key}.md`), fill(T('control/start-prompt.md'), {
      EMOJI: s.emoji, NAME: s.name, ROLE: s.role, KEY: s.key, AGENT_LIST: s.agents.map(agentName).join(', '),
    }));
  }

  // ---------- agents ----------
  const usedBy = {};
  for (const s of S) for (const k of s.agents) (usedBy[k] ??= []).push(s.title);
  for (const [k, titles] of Object.entries(usedBy)) {
    const a = agentKinds[k];
    const desc = `${a.desc} Helper of ${titles.join(', ')} in ${plan.project}.`.replace(/"/g, "'");
    put(path.join(agentsAbs, `${agentName(k)}.md`), [
      '---', `name: ${agentName(k)}`, `description: "${desc}"`, ...(a.tools ? [`tools: ${a.tools}`] : []), ...(a.model ? [`model: ${a.model}`] : []), '---', '',
      `You are \`${agentName(k)}\`, a helper of ${titles.join(', ')} in the ${plan.project} project (Tekflow).`, '',
      fill(a.body, { SESSION: titles.length > 1 ? 'the session that called you' : titles[0] }), '',
      `Follow the shared rules in \`${CONTROL}/RULES.md\`; they win over this file. Stay inside the area of the session that called you (\`${CONTROL}/ROLES.md\`). Never push, deploy, publish, delete, install, or message other sessions. Report back: what you did, what you checked, what is not checked.`, '',
    ].join('\n'));
  }
  return { written, conflicts, same, merged, sessions: S, control: CONTROL, root };
}

function main() {
  const args = process.argv.slice(2);
  const dry = args.includes('--dry-run');
  const planPath = args.find(a => !a.startsWith('--'));
  if (!planPath) { console.error('usage: node scaffold.mjs <plan.json> [--dry-run]'); process.exit(1); }
  let plan;
  try { plan = JSON.parse(fs.readFileSync(planPath, 'utf8')); } catch (e) { console.error(`Cannot read the plan ${planPath}: ${e.message}`); process.exit(1); }
  let res;
  try { res = build(plan, { dry }); } catch (e) { console.error(e.message); process.exit(1); }
  const { written, conflicts, same, merged, sessions: S, control, root } = res;
  const fwd = p => String(p).replace(/\\/g, '/');
  const byFolder = {};
  for (const f of written) { const k = fwd(path.relative(root, path.dirname(f))) || '.'; byFolder[k] = (byFolder[k] ?? 0) + 1; }
  console.log(`${dry ? '[dry run] ' : ''}Tekflow ${VERSION} built for ${plan.project}: ${written.length} new files, ${same.length} unchanged, ${merged.length} merged (tekflow.config.json), ${conflicts.length} kept (new version written next to them).`);
  for (const [k, n] of Object.entries(byFolder)) console.log(`  ${k}/  ${n} file${n > 1 ? 's' : ''}`);
  if (conflicts.length) console.log(`\nYou already had these files, so they were left alone; the new version is next to each (compare, then keep one):\n${conflicts.map(f => '  ' + fwd(path.relative(root, f))).join('\n')}`);
  const todoFiles = dry ? [] : [...written, ...same].filter(f => !f.endsWith('.keep') && /\.(md|json)$/.test(f) && fs.existsSync(f)).map(f => [f, fs.readFileSync(f, 'utf8').split('\n').map((l, n) => /TODO\((owner|master|creative)\)/.test(l) ? n + 1 : 0).filter(Boolean)]).filter(([, ls]) => ls.length);
  console.log(`\nStill to fill in (TODO lines): ${todoFiles.length ? '' : 'none'}`);
  for (const [f, ls] of todoFiles) console.log(`  ${fwd(path.relative(root, f))}: line${ls.length > 1 ? 's' : ''} ${ls.join(', ')}`);
  console.log(`\nThe team (start prompt for each in ${control}/start-prompts/):`);
  for (const s of S) console.log(`  ${s.title} (model: ${s.model}): first job: ${s.firstTask[0]}`);
  console.log('\nNot switched on (each needs the owner\'s yes, see flow/reference/opt-ins.md): connector deny rules, pre-commit path check, Skills Triggering.');
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) main();
