# Changelog

## 2.0.2
- [track]: « Where each session stopped »: one lane per work session on a shared date axis; click a lane for its road (requests, steps, where it stopped, what is not ticked off, what it asks you). Read from local chat files only, incrementally, private sessions skipped before reading; unanswered session questions join the waiting list. New `track/sessions_road.py` + `test_sessions_road.py`. Messages passed on by other sessions (`turnOrigin` peer, host_synthetic, sdk) and side-session events are no longer taken as the owner's words in `private/quotes.json`.

## 2.0.1
Fixes from an independent deep scan.

Safety
- Check station: answers only on 127.0.0.1 / localhost (blocks DNS rebinding); saving needs JSON, no foreign origin and a random token made at each start; only items in `items.json` can be judged and their label comes from there; the owner's notes reach `TO-DO.md` as one quoted plain-text line, capped. Clear message when the port is already in use. With no stages configured nothing counts as validated.
- Sweep: lines that look like secrets are hidden; messages relayed from other sessions, agents, scheduled tasks and notifications are left out; private sessions stay unread. It no longer crashes on a missing sessions list or a broken state file.
- [track]: the same relayed and automated messages are no longer taken as the owner's words; the owner's ruling words are kept as private candidates and never copied to the page automatically; `data.json`, `track.html` and `narrative.json` are git-ignored too.
- Scanner: more credential file names listed (never opened): SSH keys, `.npmrc`, `.netrc`, `.pypirc`, `.git-credentials`, `.aws/credentials`, `*.tfvars`, `*.jks`, `*.keystore`, `token*.json`.
- Commit path check: the user name is compared as plain text, only after a users or home folder, and only when it has 3 or more characters; macOS home folders are caught; a `core.hooksPath` inside the repository is used, one outside it is refused.

[track] then Tekflow
- [track] no longer writes `tekflow.config.json`, so a project that used [track] first still gets the first-use options. Tekflow counts as installed only with `"flow"` in `installed` or a master prompt. The scaffolder merges an existing `tekflow.config.json` instead of writing a `.tekflow-new`, and points [track] at its existing data (`trackDir`), so [track] reads the real owner questions afterwards.

Workflow
- tekeco: the Master's start line is copied word for word from `tekeco/START-LINE.md` (with the private-sessions guard) and names the skill folder; the new session it starts runs the intake, the brief and the audit (tekeco/SKILL.md step 4 notes this case).
- Security: required once the project has a git remote; or, if the owner chooses, the Master runs the Security checklist itself and says so.
- Skills Triggering: works without a session mapping (a `default` card), reads the private sessions from `sessions.json`, and the Master adds each new session id to the cards. The hook command now runs from cmd.exe, PowerShell or Git Bash alike.
- One place for parked questions (`owner-questions/<date>.md`); one meaning for « stop » (Auto stopped: nothing new without the owner's go).
- Taste rules (no version shown, no credit lines, quiet audio) are owner choices offered at install, on by default; rule numbers stay stable.

Everyday use
- Python is written `python3 (Windows: py -3)`; preflight checks for Python 3.8+ and prints the command to use. JSON goes to scripts through files: `--answers-file`, `--usage-file`.
- [track] finds transcript folders of very long project paths and of sessions started in a subfolder, and says so when it finds none.
- The skills check honours `CLAUDE_CONFIG_DIR` and no longer fails on an empty `--listed`.
- Paths in the guides start from the project root; check station commands include the control folder.
- Plain names instead of in-house words (Lab role, Builder, « [New tool] », « Outside skill in use »). `.gitattributes` keeps scripts and hooks in LF.

## 2.0.0
- One skill, three features: Tekflow (the multi-session system), tekeco (AI cost and workflow audit, bundled unchanged) and [track] (the calm progress page, now generic).
- First use: a short explanation and three options in the recommended order; nothing is written before the owner picks.
- Rules: one numbered list, version 2.0 (v1's 20 rules, the 8 v2 changes, generic build rules, the two [Auto] states).
- Master prompt: current mode, [track], tekeco in a new session, private sessions list, handoffs and backup, crash and drive-move recovery, skills archive routine, memory routine, model per session, [Checked].
- New in the control folder: owner check station, handoff template, one-file-per-day owner questions and rulings, recovery check, opt-in hooks.
- Opt-ins offered at install with their reasons: connector deny rules (project settings only), pre-commit machine-path check, Skills Triggering.
- Preflight (node, python, git) and the skills check (list + check, never downloads).
- Upgrade mode recognises an earlier Tekflow and other Master/control systems; proposes only missing pieces; never overwrites (`*.tekflow-new`).
- Files written into a project use paths relative to its root.
- Removed: the visual plan / mind map page.

## 1.0.0
- The multi-session system: scan, proposal, build on yes, start sessions; roles catalogue, rules, protocols, sweep.
