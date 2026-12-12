# [track]: the calm progress page (procedure for Claude)

When the owner types **[track]**, give them one private page, the same link every time, that brings them back into the project in a minute: how many things wait for their word, the road of dated events, what is nearly done, loose ends. Figures come from scripts, never from your estimate. Nothing wakes another session.

`<skill>` = this skill's folder (`.claude/skills/tekflow` from the project root). `<root>` = the project root. `python3` below means the Python command preflight prints: `python3`, or `py -3` on Windows (`node <skill>/scripts/preflight.mjs`).

## Where it lives
`<control>/track/` where `<control>` is Tekflow's control folder (from `tekflow.config.json`), else `<root>/_tekflow/`. If `tekflow.config.json` names `trackDir` (Tekflow was installed after [track] started, in another folder), the data stays there and the control files are still read from `<control>`. [track] never writes `tekflow.config.json` itself; its own settings are in `track.config.json`.
- `TIMELINE.md`: append-only; each line `date · kind · what · source`; kinds 🚀 live · 🏁 mission · ⚖️ ruling · 📏 rule · ⚠️ incident · 🧭 milestone.
- `narrative.json`: the words (headline, changed, almost, live, leftovers, extra waiting lines, labels, the quotes the Master chose).
- `track.config.json`: the answers to the first-use questions.
- `page/index.html` (no data, fetches `data.json`), `page/data.json`, `page/track.html` (data inside; opens from disk).
- `private/`: snapshots, `quotes.json` (the owner's own lines, verbatim), `quote-candidates.json` (the owner's words found in `rulings/<date>.md`, for the Master to choose from). Git-ignored twice: its own `.gitignore` (`*`) and a line in the project's `.gitignore` when the project uses git. Never publish or paste it.
- Also git-ignored (lines added to the project's `.gitignore`): `page/data.json`, `page/track.html` (they hold the figures and the waiting list) and `narrative.json` (the Master's words and chosen quotes). Commit them only if the owner asks.

## First use (no `track.config.json` yet)
1. Ask at most 3 questions in one message, each with your recommended answer (AskUserQuestion when available):
   - **What counts as progress?** a label (« features shipped », « chapters written ») and its source: `manual` (two numbers), `checklist:<file>` (ticked `- [x]` boxes), `ledger-rows`, or `git-tags`.
   - **Where are releases recorded?** `auto` (Tekflow's `LEDGER.md`, else git tags), `git-tags`, or `file:<path>`.
   - **What waits on you?** `auto` (Tekflow's owner-questions files), or `none` (you write the lines in narrative.json).
   Skip a question the project already answers (for example Tekflow installed → releases and waiting are `auto`).
2. Write the answers to a file in your scratchpad (never in the project), for example `answers.json`: `{"progress":{"label":"features shipped","source":"checklist:docs/ROADMAP.md"}}`. Then run:
   ```
   python3 "<skill>/track/track.py" init --project "<root>" --answers-file "<scratch>/answers.json"
   ```
   (`--answers '<json>'` also works in bash, but inline JSON quoting breaks in PowerShell and cmd.)
   It creates the folders, writes the config and the page, and backfills the timeline once from: git (first commit, tags, merges, pushes seen in the remote reflogs), Tekflow's dated files (LEDGER rows, `rulings/<date>.md`, technical rulings, dated plans, reports, briefs, handoffs), the project's `CHANGELOG.md`, and this project's chat transcripts (date of the first session; the owner's lines saved verbatim to `private/quotes.json`).
3. Read `TIMELINE.md` and `narrative.json`; write the headline, `changed`, `almost`, `live`, `leftovers`. For a few big moments, attach the owner's words: copy a line **exactly** from `private/quotes.json` or `private/quote-candidates.json` into `timelineQuotes` (nothing is copied there automatically) (`"<date>|<start of the line>": {"quote": "...", "source": "chat, <date>"}`). A quote is copied or left out, never rewritten.
4. Then do a normal refresh (below).

### This project's transcript folder (how it is found)
Claude Code keeps each project's chats in `<config>/projects/<encoded path>/*.jsonl`, where `<config>` is `$CLAUDE_CONFIG_DIR` if set, else `~/.claude` (Windows: `%USERPROFILE%\.claude`), and `<encoded path>` is the project's absolute path with every character that is not a letter or digit replaced by `-` (for example a project at `/home/<user>/my.app` → `-home-<user>-my-app`). Two more cases are found: a very long path, which Claude Code shortens (it keeps the start and adds a hash; found by that start), and sessions started in a subfolder of the project (their own folder, named after the subfolder; used only when their transcripts say they ran inside this project, so a sibling project with a similar name is never read). If no folder is found, `init` says so (`transcriptNote`) and the timeline uses git and files only. Only top-level files are read (not subagent logs), only `user` lines that are plain owner text: tool results, system blocks, commands, messages relayed from other sessions or agents, scheduled tasks, notifications, very long pastes and anything that looks like a secret are skipped. Sessions on Tekflow's private list are skipped. The script never prints the text.

## Every later [track] (data only)
1. Read the usage meter if you have it (for example `get_usage`), as percentages.
2. Write the meter to a scratchpad file, for example `usage.json`: `[{"label":"of this 5-hour window","value":28},{"label":"of the week","value":40}]`. Then run:
   ```
   python3 "<skill>/track/track.py" refresh --project "<root>" --usage-file "<scratch>/usage.json"
   ```
   New snapshot; new timeline lines from the same sources (append-only, never edits old lines); `data.json` and `track.html` rebuilt. Exit code 1 = a timeline line has no short label: add it to `narrative.json` → `timelineShort` (key `"<date>|<start of the line>"`, at most 48 characters) and run again. Lines you add by hand to `TIMELINE.md` need a label too.
3. Update `narrative.json` (headline, changed since the last [track], almost, leftovers) and run `refresh` once more if you changed it (or `python3 "<skill>/track/build_data.py" "<control>/track"`).
4. Check: `python3 "<skill>/track/test_data.py" "<control>/track"` must pass.
5. Show the page:
   - **With artifact tools:** first time, publish `page/index.html` and `page/data.json` as one private artifact and save its slug in `track.config.json` → `artifact`. Later, republish **only `data.json`** to the same slug (patch), so the link never changes.
   - **Without:** give the owner the path of `page/track.html`; it opens from disk with no server.
6. Answer in five lines: what waits (count, oldest), what changed, what is nearly done, the link.

## Where each session stopped (optional)
The page can show one lane per work session (newest first, each request a dot: full when finished, half while open, empty when a newer request pushed it aside). Clicking a lane opens that session's road: its requests as stops, their steps, where it stopped, the steps not ticked off and the question it is waiting on. Nothing wakes a session: it reads this project's chat files on this computer.
1. At each [track], write the session list from the app (for example `list_sessions`) to `private/sessions-list.json`:
   `{"readAt": "<ISO time>", "private": [ids never read], "privateFolders": [folder names never read], "sessions": [{"id", "title", "cwd", "lastActivityAt" (ISO time, or "live" for your own session), "cli" (the transcript id, when you know it)}]}`.
   Tekflow's `sessions.json` → `privateSessions` (and their `transcript` ids) are added to `private` for you.
2. `refresh` then runs `sessions_road.py`: private transcripts are skipped by id before they are opened, and by working folder after reading only the first lines; only new bytes of each file are read (`private/sessions-index.json`); the result goes to `private/sessions.json`, and only what the page shows goes to `data.json`.
3. Each transcript is matched to a session by the given `cli` id, else by its title lines and the time of its last line, else by time alone. Same-title chats that end just before the matched one are its earlier parts. Anything else is listed as unmatched and left out, never guessed.
4. A request starts at a plan with scope `first_task` / `new_task`, or at the first plan after the owner's own new message (an answer to the session's own question continues the same request; messages passed on by other sessions too). The page shows the owner's message as the request's title (140 characters at most) with a short label from its last recap or first step; set your own label in `narrative.json` → `sessionLabels` (`{"<request id>": "label"}`, ids are in `private/sessions.json`). A question the session asked and nobody answered joins the waiting list as « Sessions asking you ».
5. Tests: `python3 "<skill>/track/test_sessions_road.py"` (parser, with fake chat files). `?session=<n>` opens the n-th lane on load (with `?still`, for screenshots).

## Rules
- Unknown stays unknown: a source that cannot be read shows nothing, never a guess.
- The page holds no data; `data.json` holds no private quotes except those you copied on purpose into `narrative.json` (the script never copies one there).
- Never publish the private folder; never put the owner's personal details in the page.
- Waiting lines from Tekflow's owner-questions carry the file they came from; lines you add carry `askedOnSource`.
