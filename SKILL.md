---
name: tekflow
description: Use when someone types /tekflow, [track], [Auto], [Checked] or tekeco; when they want several Claude sessions run on one project by a coordinating Master; when they ask what their AI setup costs or why limits run out; when they want one page showing where the project stands; or when the project has a tekflow.config.json, a _tekflow folder or an older Master/control folder. It bundles tekeco (the cost and workflow audit), so a separate tekeco skill is not needed.
---

# Tekflow

One skill, three features: **Tekflow** (a Master session coordinates specialised sessions under shared rules), **tekeco** (an AI cost and workflow audit), **[track]** (a calm page: what waits for the owner, the road so far). It knows nothing about any project; it learns the project on first use. Version: `VERSION`. Plain guide for the owner: `GUIDE.md`.

## Every time
- Install line: this folder belongs in `<project>/.claude/skills/tekflow/`. On first use say « Tekflow <VERSION> found in <this folder> ».
- Run `node "<this folder>/scripts/preflight.mjs"` once per session. If `node` itself is not found, say plainly: « Node.js is missing; install it from nodejs.org, then start a new session. » Preflight prints the Python command for this machine (`python3`, or `py -3` on Windows): use it wherever these files write `python3`.
- Pass JSON to scripts through files (`--answers-file`, `--usage-file`), not inline: inline JSON quoting breaks in PowerShell and cmd.
- Safety: read-only until the owner's yes; never open personal or credential files (names only); never print secrets; no push, deploy, delete, payment, download, install or session start without the owner's own words; the owner's words are quoted exactly or left out.

## First use (the Tekflow system is not installed: no `<control>/MASTER-PROMPT.md`, and `tekflow.config.json` is missing or does not list `"flow"` in `installed`)
A `_tekflow/track/` folder made by [track] alone does not count: the project is still on first use for options 1 and 2.
Write nothing. Explain in about ten lines, in simple words, then offer the three options in this order, each with its example, and wait for the owner's pick:

1. **Tekflow: implant the system.** I scan the project (read-only) and propose a small team of sessions: a Master that sees everything, two advisers (technique, creative), a Lab for new skills, and builders only where the project needs them, with shared rules. Nothing is built before your yes. *Example: « 1 » → a one-page proposal: 6 sessions, their jobs, 6 rules, 4 questions for you.*
2. **tekeco: audit what the AI work costs.** Your Master (or I, the first time) starts a **new** session that measures token use and workflow waste and proposes fixes. *Example: « 2 » → a new session « 🧮 tekeco [Audit] » starts with a ready line; you answer at most 3 questions.*
3. **[track], when needed: the calm page.** One private page: how many things wait for your word, the road of dated events, what is nearly done. *Example: « 3 » or « [track] » → 3 short questions, then the page, built from git and your files.*

Recommended order: 1, then 2, then 3 when you want the page. If the scan finds an older Master or control system, say that option 1 will run in upgrade mode (only missing pieces, nothing overwritten).

## Commands
| The owner says | Do | Read first |
|---|---|---|
| « 1 », « install », « set up my sessions » | scan → proposal → build on yes → opt-ins → start sessions | `flow/INSTALL.md` |
| `/tekflow` (control folder exists) | become the Master | `<control>/MASTER-PROMPT.md` |
| `/tekflow scan` | steps 1–2 only, read-only (also: project grew, new session needed) | `flow/INSTALL.md` |
| `/tekflow add <role>` | propose one session, same yes gate | `flow/reference/roles-catalog.md` |
| `/tekflow upgrade` | upgrade mode | `flow/reference/scan-and-propose.md` § 5 |
| « 2 », « tekeco », « audit our AI costs » | start it in a NEW session | `tekeco/START-LINE.md` |
| « 3 », « [track] » | first use or data refresh | `track/README.md` |
| `/tekflow skills` | list + check of the skills Tekflow uses | `REQUIRED-SKILLS.md` |
| `/tekflow opt-ins` | offer connector deny rules, commit path check, Skills Triggering | `flow/reference/opt-ins.md` |
| `/tekflow guide` | explain in short | `GUIDE.md` |
| [Auto], « stop », [Checked], [New tool] | modes and protocols | `flow/reference/protocols.md` |

## Files
| Path | What |
|---|---|
| `GUIDE.md` | the owner's guide: each feature, how to use it, why it matters |
| `flow/` | the system: `INSTALL.md`, `guide/HOW-IT-WORKS.md`, `reference/` (rules v2.0, protocols, roles, proposal + plan.json, opt-ins), `scripts/` (scan, scaffold, sweep, opt-ins, recovery), `templates/` |
| `tekeco/` | the audit recipe (bundled; one note added for the Tekflow case) and `START-LINE.md` |
| `track/` | `track.py`, `build_data.py`, the page, tests, `README.md` |
| `check_skills.py`, `REQUIRED-SKILLS.md` | the skills check |
| `scripts/preflight.mjs` | node, python, git check |
| `VERSION`, `CHANGELOG.md` | the version and what changed |
