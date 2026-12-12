# [track]: the calm progress page (procedure for Claude)

When the owner types **[track]**, give them one private page, the same link every time, that brings them back into the project in a minute: how many things wait for their word, the road of dated events, what is nearly done, loose ends. Figures come from scripts, never from your estimate. Nothing wakes another session.

`<skill>` = this skill's folder. `<root>` = the project root. Python: `py -3` on Windows, `python3` elsewhere (run `node <skill>/scripts/preflight.mjs` if unsure).

## Where it lives
`<control>/track/` where `<control>` is Tekflow's control folder (from `tekflow.config.json`), else `<root>/_tekflow/`:
- `TIMELINE.md`: append-only; each line `date · kind · what · source`; kinds 🚀 live · 🏁 mission · ⚖️ ruling · 📏 rule · ⚠️ incident · 🧭 milestone.
- `narrative.json`: the words (headline, changed, almost, live, leftovers, extra waiting lines, labels, quotes).
- `track.config.json`: the answers to the first-use questions.
- `page/index.html` (no data, fetches `data.json`), `page/data.json`, `page/track.html` (data inside; opens from disk).
- `private/`: snapshots, `quotes.json` (the owner's own lines, verbatim). Git-ignored twice: its own `.gitignore` (`*`) and a line in the project's `.gitignore` when the project uses git. Never publish or paste it.

## First use (no `track.config.json` yet)
1. Ask at most 3 questions in one message, each with your recommended answer (AskUserQuestion when available):
   - **What counts as progress?** a label (« features shipped », « chapters written ») and its source: `manual` (two numbers), `checklist:<file>` (ticked `- [x]` boxes), `ledger-rows`, or `git-tags`.
   - **Where are releases recorded?** `auto` (Tekflow's `LEDGER.md`, else git tags), `git-tags`, or `file:<path>`.
   - **What waits on you?** `auto` (Tekflow's owner-questions files), or `none` (you write the lines in narrative.json).
   Skip a question the project already answers (for example Tekflow installed → releases and waiting are `auto`).
2. Run:
   ```
   py -3 "<skill>/track/track.py" init --project "<root>" --answers '{"progress":{"label":"features shipped","source":"checklist:docs/ROADMAP.md"}}'
   ```
   It creates the folders, writes the config and the page, and backfills the timeline once from: git (first commit, tags, merges, pushes seen in the remote reflogs), Tekflow's dated files (LEDGER rows, `rulings/<date>.md`, technical rulings, dated plans, reports, briefs, handoffs), the project's `CHANGELOG.md`, and this project's chat transcripts (date of the first session; the owner's lines saved verbatim to `private/quotes.json`).
3. Read `TIMELINE.md` and `narrative.json`; write the headline, `changed`, `almost`, `live`, `leftovers`. For a few big moments, attach the owner's words: copy a line **exactly** from `private/quotes.json` into `timelineQuotes` (`"<date>|<start of the line>": {"quote": "...", "source": "chat, <date>"}`). A quote is copied or left out, never rewritten.
4. Then do a normal refresh (below).

### This project's transcript folder (how it is found)
Claude Code keeps each project's chats in `<config>/projects/<encoded path>/*.jsonl`, where `<config>` is `$CLAUDE_CONFIG_DIR` if set, else `~/.claude` (Windows: `%USERPROFILE%\.claude`), and `<encoded path>` is the project's absolute path with every character that is not a letter or digit replaced by `-` (for example a project at `/home/<user>/my.app` → `-home-<user>-my-app`). Only that folder is read, only its top-level files (not subagent logs), only `user` lines that are plain owner text: tool results, system blocks, commands, other sessions' messages, very long pastes and anything that looks like a secret are skipped. Sessions on Tekflow's private list are skipped. The script never prints the text.

## Every later [track] (data only)
1. Read the usage meter if you have it (for example `get_usage`), as percentages.
2. Run:
   ```
   py -3 "<skill>/track/track.py" refresh --project "<root>" --usage '[{"label":"of this 5-hour window","value":28},{"label":"of the week","value":40}]'
   ```
   New snapshot; new timeline lines from the same sources (append-only, never edits old lines); `data.json` and `track.html` rebuilt. Exit code 1 = a timeline line has no short label: add it to `narrative.json` → `timelineShort` (key `"<date>|<start of the line>"`, at most 48 characters) and run again. Lines you add by hand to `TIMELINE.md` need a label too.
3. Update `narrative.json` (headline, changed since the last [track], almost, leftovers) and run `refresh` once more if you changed it (or `py -3 "<skill>/track/build_data.py" "<control>/track"`).
4. Check: `py -3 "<skill>/track/test_data.py" "<control>/track"` must pass.
5. Show the page:
   - **With artifact tools:** first time, publish `page/index.html` and `page/data.json` as one private artifact and save its slug in `track.config.json` → `artifact`. Later, republish **only `data.json`** to the same slug (patch), so the link never changes.
   - **Without:** give the owner the path of `page/track.html`; it opens from disk with no server.
6. Answer in five lines: what waits (count, oldest), what changed, what is nearly done, the link.

## Rules
- Unknown stays unknown: a source that cannot be read shows nothing, never a guess.
- The page holds no data; `data.json` holds no private quotes except those you copied on purpose into `narrative.json`.
- Never publish the private folder; never put the owner's personal details in the page.
- Waiting lines from Tekflow's owner-questions carry the file they came from; lines you add carry `askedOnSource`.
