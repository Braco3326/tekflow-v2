#!/usr/bin/env node
// Undo Skills Triggering: switches it OFF at once and takes its hook out of the project settings.
// Deletes nothing: a backup of the settings file is kept as settings.json.before-undo; the cards and usage log stay.
// usage: node undo.mjs [--project <project root>]   (default: the folder holding tekflow.config.json above this one)
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const here = path.dirname(fileURLToPath(import.meta.url))
const a = process.argv.slice(2)
let root = a.includes('--project') ? path.resolve(a[a.indexOf('--project') + 1]) : null
if (!root) { let d = here; while (d !== path.dirname(d)) { if (fs.existsSync(path.join(d, 'tekflow.config.json'))) { root = d; break } d = path.dirname(d) } }
fs.writeFileSync(path.join(here, 'OFF'), 'Skills Triggering is off. Delete this file to switch it back on.\n')
console.log('Switched OFF (file OFF created).')
const f = root && path.join(root, '.claude', 'settings.json')
if (!f || !fs.existsSync(f)) { console.log('No project settings file found: nothing else to undo.'); process.exit(0) }
const s = JSON.parse(fs.readFileSync(f, 'utf8'))
const list = s.hooks?.UserPromptSubmit ?? []
const kept = list.filter((g) => !(g.hooks ?? []).some((h) => String(h.command).includes('skills-triggering/trigger.mjs')))
if (kept.length === list.length) { console.log('Its hook was not in the project settings.'); process.exit(0) }
fs.copyFileSync(f, f + '.before-undo')
if (kept.length) s.hooks.UserPromptSubmit = kept; else delete s.hooks.UserPromptSubmit
if (s.hooks && !Object.keys(s.hooks).length) delete s.hooks
fs.writeFileSync(f, JSON.stringify(s, null, 2) + '\n')
console.log('Its hook was removed from .claude/settings.json (backup: settings.json.before-undo). Start a new session for it to take effect.')
