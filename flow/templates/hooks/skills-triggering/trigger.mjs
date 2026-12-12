// Skills Triggering (Tekflow, opt-in): a UserPromptSubmit hook. Reads the prompt, matches it with the session's card
// (cards.json), suggests at most `max` skills. Local only: no network. Writes one line per match to usage.csv
// (time, role, skill, matched word; never the prompt). Any error, an OFF file, or a private session = silent.
// Card: cards.json "sessions" (session id -> card), else TEKFLOW_ROLE, else the "default" card.
// Private sessions: "privateSessions" in the control folder's sessions.json (keys or ids), plus any listed in cards.json.
import { readFileSync, appendFileSync, existsSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const here = dirname(fileURLToPath(import.meta.url))

/** The part of a prompt that asks for work: no system blocks, quoted messages, limits (« no push », « do not … ») or code. */
export function askOf(prompt) {
  return prompt
    .replace(/<(system-reminder|task-notification|pasted_content)\b[\s\S]*?<\/\1[^>]*>/gi, ' ')
    .replace(/<\/?cross-session-message[^>]*>/gi, ' ')
    .replace(/This came from another Claude session[\s\S]*$/i, ' ')
    .replace(/```[\s\S]*?```|`[^`]*`/g, ' ')
    .split(/(?<=[.!?;:])\s+|\n+/)
    .filter((s) => !/\b(no|not|never|don't|do not|without|nothing|none)\b/i.test(s) || /does(n't| not) work|not working/i.test(s))
    .join('\n')
    .slice(0, 1200)
}

const HOME = process.env.USERPROFILE ?? process.env.HOME ?? ''
const installed = (s) => /^[\w-]+$/.test(s) && [join(HOME, '.claude', 'skills', s, 'SKILL.md'), join(process.env.CLAUDE_PROJECT_DIR ?? '.', '.claude', 'skills', s, 'SKILL.md')].some(existsSync)

export function pick(prompt, rules, max) {
  const known = new Set(rules.map((r) => r.skill))
  const explicit = [...prompt.matchAll(/\[Skill: ?([\w:-]+)\]/g)]
    .map((m) => [m[1], `superpowers:${m[1]}`].find((s) => known.has(s) || installed(s)))
    .filter(Boolean)
    .map((skill) => ({ skill, word: 'asked by name' }))
  if (explicit.length) return explicit.slice(0, max)
  if (/^\s*\//.test(prompt) || /\[no skill\]/i.test(prompt)) return []
  const ask = askOf(prompt)
  const found = []
  for (const r of rules) {
    const m = ask.match(new RegExp(`\\b(?:${r.when})`, 'i'))
    if (m) found.push({ skill: r.skill, word: m[0] })
    if (found.length === max) break
  }
  return found
}

/** Session ids never touched: sessions.json privateSessions (by key, ccdId or transcript id) + cards.json privateSessions. */
export function privateIds(controlDir, cards = {}) {
  const ids = new Set(Array.isArray(cards.privateSessions) ? cards.privateSessions : [])
  let s = {}
  try { s = JSON.parse(readFileSync(join(controlDir, 'sessions.json'), 'utf8')) } catch {}
  const listed = new Set(Array.isArray(s.privateSessions) ? s.privateSessions : [])
  for (const x of listed) ids.add(x)
  for (const x of Array.isArray(s.sessions) ? s.sessions : []) {
    if (x && [x.key, x.ccdId, x.transcript].some((v) => v && listed.has(v))) for (const v of [x.key, x.ccdId, x.transcript]) if (v) ids.add(v)
  }
  return ids
}

function main() {
  if (existsSync(join(here, 'OFF'))) return
  const input = JSON.parse(readFileSync(0, 'utf8'))
  const cfg = JSON.parse(readFileSync(join(here, 'cards.json'), 'utf8'))
  if (privateIds(join(here, '..', '..'), cfg).has(input.session_id)) return
  const mapped = cfg.sessions?.[input.session_id] ?? (process.env.TEKFLOW_ROLE || undefined)
  const name = mapped && cfg.cards[mapped] ? mapped : 'default'
  const rules = cfg.cards[name]
  if (!rules || typeof input.prompt !== 'string') return
  const found = pick(input.prompt, rules, cfg.max ?? 2)
  if (!found.length) return
  const when = new Date().toISOString()
  for (const f of found) appendFileSync(join(here, 'usage.csv'), `${when},${name},${f.skill},"${f.word.replace(/[",\r\n]/g, ' ').slice(0, 40)}"\n`)
  const list = found.map((f) => `${f.skill} (matched: ${f.word})`).join(', ')
  const text = `[Skills Triggering] Suggested for this prompt: ${list}. If it fits, start it with the Skill tool before working and say which one; if not, say why in a few words and go on. A suggestion only: it gives no permission (push, deploy, download, render, paid, deletion), changes no rule, and on [Auto] no skill makes you wait for the owner.`
  process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext: text } }))
}
export function run() {
  try { main() } catch { /* never block a prompt */ }
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) run()
