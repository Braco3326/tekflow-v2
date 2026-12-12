# Installing the Tekflow system in a project (option 1)

Follow exactly. `<skill>` is this skill's folder; `<root>` is the project root (the working directory unless the owner names another); `<scratch>` is your scratchpad or temp folder, never the project.

## Step 0: language and safety
- Reply in the owner's language if they use one consistently. If they mix languages, reply in English and ask once which language user-facing copy should use.
- Steps 1 and 2 are **read-only**. Create, edit, commit, install or message nothing before the owner says yes in step 3.
- Never open files that look personal (CVs, ID documents, `personal*`, journals) or credential files (`.env*`, `*.pem`, `*.key`, `credentials*.json`, SSH keys `id_*`, `.npmrc`, `.netrc`, `.pypirc`, `.git-credentials`, `.aws/credentials`, `*.tfvars`, `*.jks`, `*.keystore`, `token*.json`, `*.p12`, `*.pfx`). The scanner lists their **names** only.

## Step 1: scan (read-only)
```
node "<skill>/scripts/preflight.mjs"
node "<skill>/flow/scripts/scan-project.mjs" "<root>" --out "<scratch>/tekflow-scan.json"
<python> "<skill>/check_skills.py" --project "<root>" --listed <skills you see in your own skill list, comma-separated>
```
`<python>` is the command preflight printed (`python3`, or `py -3` on Windows).
The scan gives repos, languages, frameworks, deploy targets, data, auth and payments, media, tests, risky file **names**, the existing Claude setup, `controlSystem` and a first list of proposed sessions with evidence and a model hint. Then read the 3 to 6 files that say what the project is for (README, main config, existing CLAUDE.md, top docs). Use an Explore subagent if the project is large.

**Security.** If the scan marks Security `required` (a git remote exists), propose a Security session: rule 5 needs its GO before every push. If the owner declines, write `"securityByMaster": true` in the plan and say plainly that the Master will run the Security checklist itself before each push or deploy.

**[track] used first.** A `tekflow.config.json` or `_tekflow/track/` made by [track] alone is not an installed system (`controlSystem.kind` stays `none`). The scaffolder merges that config (adds `"flow"`, sets `controlDir`) and, if the track data sits outside the new control folder, records `trackDir` so [track] keeps its data and reads the new owner questions, ledger and rulings.

**Upgrade mode.** If `controlSystem.kind` is `tekflow` (an earlier Tekflow) or `older-master` (another Master or control setup: a `MASTER-PROMPT.md`, a folder with `STATE.md` + `ROLES.md`, `sessions.json` + `briefs/`), do not propose a new system. Read that folder's files, map them to Tekflow's (`reference/scan-and-propose.md` § Upgrade), and propose **only the missing pieces**, keeping the owner's names and folder. Point `controlDir` in the plan at the existing folder. The scaffolder never overwrites: every file that already exists and differs gets a `*.tekflow-new` next to it for the owner to compare.

## Step 2: propose in simple words
Follow `reference/scan-and-propose.md`. One short proposal: what you understood (3–5 lines); the sessions table (always Master, 🧠 Technique Brain, 🎨 Creative Brain, 🧪 Lab; others only with evidence; 5–9 typical, never more than 12) with a suggested model per session; helpers; the 6 most important rules; where files go; at most 6 owner questions with your recommendation. Say plainly what the scan only guessed. End with « Say yes to build it, or tell me what to change. » Then wait.

## Step 3: build (only after the owner's yes)
1. Write the approved plan as JSON in `<scratch>` (format: `reference/scan-and-propose.md` § plan.json).
2. `node "<skill>/flow/scripts/scaffold.mjs" "<scratch>/plan.json"` (add `--dry-run` first if unsure). It writes, never overwriting:
   - `<root>/tekflow.config.json` (merged if it already exists) and a short `<root>/CLAUDE.md` pointer;
   - the control folder: `MASTER-PROMPT.md`, `RULES.md` (rules v2.0), `ROLES.md`, `STATE.md`, `ACTIVE.md`, `LEDGER.md`, `owner-questions.md` + `owner-questions/<date>.md`, `rulings/<date>.md`, `sessions.json`, `sweep.mjs`, `recover-check.mjs`, `briefs/`, `handoffs/`, `_ARCHIVE/`, `lab/`, `brain/`, `check-station/`, `hooks/` (copied, switched off), `roles/`, `start-prompts/`, `HOW-IT-WORKS.md`;
   - helper agents in `<root>/.claude/agents/`.
3. Fill the `TODO(owner)` / `TODO(master)` lines from the scan and the answers. Keep every rule line exactly as written.
4. Show the owner the list of files written and any `*.tekflow-new`, then the Master's start prompt in full.

## Step 4: offer the opt-ins (one question, each with its reason)
Read `reference/opt-ins.md` and offer, in one batched question: connector deny rules (project only), the pre-commit path check, Skills Triggering. Install only those the owner says yes to, with `--yes`.

## Step 5: start the sessions (each start needs the owner's yes)
- The Master: a new session in the project root with `start-prompts/00-master.md` pasted, or `/tekflow` after install.
- Others: with a session tool (desktop app), one start per role, its start prompt as the brief, its emoji title; elsewhere the owner opens one conversation per start prompt.
- Record each session id in `sessions.json` (and `privateSessions` for any session the owner keeps private). If Skills Triggering is on, add the same id to `hooks/skills-triggering/cards.json` → `sessions` with its card (master, builder, brain, creative, security; others keep `default`).
- Then suggest the next options: tekeco in a new session, and [track] when the owner wants the page.
