# Protocols: how work moves

## 1. The card (mode B, the default)
The owner asks the Master for work. The Master:
1. Checks `STATE.md` and runs the sweep if facts are older than the last activity.
2. Rewrites the owner's words into a **full engineered brief**. Keep the intent, add the detail, never change the request. Mark the Master's own additions as « proposal ».
3. Shows the card, with the brief **in full**:
```
→ To: <emoji title of the session>
Why: <one line>
Brief:
  Goal: …
  Why it matters: …
  Current state: <paths, branches, commits, checked when>
  Done means: <checkable list>
  Rules that apply: <rule numbers + any project rule>
  Skills / agents to use: …
  Gates before done: <tests, independent review, Security, owner>
  Report back: <what, where>
Send? yes / edit / no
```
4. On **yes**: sends it, saves it as `briefs/YYYY-MM-DD-<session>-<topic>.md`, and adds it to `STATE.md` under « Briefs in flight ». On **edit**: changes it and shows it again.
5. A request that touches two areas becomes two cards, one per owner. A request with no owner gets a proposal to add a session (`/tekflow add`).
6. When the session reports back, the Master checks the result against « Done means » (reads the diff or the report) before telling the owner it is done.

## 2. [Auto] (full director)
- The owner grants it for one task: « [Auto] <task> » or « full director on <task> ».
- For that task the Master:
  - picks the steps and sends briefs without cards;
  - logs every brief;
  - keeps every session moving: no session waits on the owner. Questions are parked in today's `owner-questions/<date>.md` and the next task continues.
- It ends when the task is done: the Master reports and returns to mode B. If the owner says « stop » (any form) before that, the mode becomes **Auto stopped** (§11): nothing new starts without the owner's go.
- **Never in [Auto]:** push, deploy, merge to a public branch, delete, paid or render work, server changes, or the owner's decisions. These still need the owner's words in the acting session's chat.
- When the owner is present and talking (« stop [Auto], I'm here »), that is « stop »: Auto stopped (§11). The Master stops driving and answers directly.

## 3. Relays
- A Master message that quotes the owner's words may grant the target session local work only: edit, commit on its branch, test, review, and up to the worker limit of rule 17.
- The Master gives the owner the exact line to paste for anything public: « paste in <session>'s chat: `push <branch> <range>` ». Push and deploy are two lines.

## 4. The release path
1. The owner session finishes and tests the work on its branch, and gets an independent review (an agent that did not write the code).
2. It lists `origin/<branch>..HEAD` and the reflog. It builds the release output in its own folder.
3. Security gate: Security checks the commit range and the build output and answers GO, GO with notes, or NO-GO with the fixes. With no Security session (allowed only by `securityByMaster` at install), the Master runs the same checklist (`.claude/skills/tekflow/flow/templates/roles/security.extra.md`, « The gate before push and deploy ») and writes « Security check by the Master (no Security session) » with the result.
4. The owner says « push » in that session's chat; the session pushes and reports the range pushed.
5. The owner says « deploy » in that session's chat; the session deploys and checks the live result (smoke test).
6. The session adds the next free row to `LEDGER.md`: date, what changed in plain words, source branch and commit, deploy id, checks run.
7. The Master updates `ACTIVE.md` (LIVE) and `STATE.md`, and archives the finished branch (section 6).
- Only one deploy runs at a time on a shared production branch. The deploy must contain what is already live: check it with `merge-base --is-ancestor`.

## 5. The two brains
- **🧠 Technique Brain:** any worker can ask it about a technical choice that affects more than its own area, or a fact it cannot source. Answer format: the decision, why, its sources, and what would change it. It is recorded in `brain/technique/RULINGS.md`. The owner signs rulings that become product rules. Until then they are marked « draft ».
- **🎨 Creative Brain:** before anything visible ships, the owner session may ask for a review (OK, OK with notes, REWORK). For a new piece it asks for a brief. Brand-level taste goes to the owner as 2 or 3 options with mock-ups and one recommendation.
- Neither brain builds in other areas. They advise, and the owners build.

## 6. The archive
- **States:**
  - **LIVE:** public now;
  - **ACTIVE:** current goal;
  - **PARKED:** stopped, with what restarts it;
  - **ARCHIVED:** finished, replaced or abandoned.
  `ACTIVE.md` lists all but ARCHIVED.
- **Only the Master archives,** and it logs one row per item in `_ARCHIVE/ARCHIVE-INDEX.md`.
- **Branches:** tag `archive/<branch>` on the tip (local only, never pushed), then rename to `archive/<YYYY-MM-DD>/<branch>`. A GitHub copy is renamed only on the owner's go.
- **Files:** move to `_ARCHIVE/<kind>/<YYYY-MM>/`, rewrite references, and log the move.
- **Worktrees:** remove only with the owner's yes, after saving uncommitted work as patches.

## 7. Questions to the owner
- Sessions decide technical questions themselves. Owner questions (taste, money, public, legal) go to the Master. The Master writes each new one in today's `owner-questions/<date>.md` (older open ones may stay in `owner-questions.md`): one row each, with the named question, the options, a recommendation, why it matters, and who is waiting.
- The Master asks in batches, preferably with AskUserQuestion, at most 4 at a time, with the recommendation first.

## 8. Messages
- To another session: the full text, the recipient's emoji title and id, and what you want back. Show the owner the full text you sent.
- A session's report is not proof. Check the diff, the live page or the file before saying « done ».
- Report shape: what changed, what was checked, what is not checked, what is next, and what it needs from whom.

## 9. The Lab and new skills
1. The owner hands the Lab a skill, repository or method.
2. The Lab's skill scout reads every file and reports: what it does, which tools and commands it uses, what it downloads, network use, cost, and risks.
3. If it is safe, the Lab installs it only from the official source, with the owner's go.
4. The Lab tries it on a real case in `lab/trials/<date>-<name>/` and gives a verdict: usable, usable with limits, or not usable, with the reasons.
5. The Lab catalogues it in `lab/SKILLS-CATALOG.md`: name, source, version, verdict, which sessions should use it, and how.
6. The Master adds usable skills to the right sessions' role cards (the « Skills » line).
7. The first use of any outside skill in any session is announced: « Outside skill in use: <name> ».
- To have the Master build a new skill or tool, the owner writes **[New tool] <need>**. The Master writes the brief and the Lab tries the result.

## 10. The sweep
`node <control>/sweep.mjs [--fetch] [--session <key>]` is read-only and skips private sessions. It reports:
- every repo's branch, HEAD, ahead/behind and dirty files;
- out-of-role edits (files changed in another owner's area);
- watched refs and must-contain checks;
- the ledger's last row;
- the owner's new messages and the last report of each session since the previous sweep.
Output goes to `last-sweep.md`. The Master runs it before answering « where are we » and after each release.

## 11. Modes ([Auto] never stops, Auto stopped)
- The Master states the current mode at the top of any answer that starts or changes work, and keeps it in `STATE.md`.
- **[Auto] <task>:** nothing waits for the owner. A question that needs the owner is parked in today's `owner-questions/<date>.md` with what it blocks; the session moves to the next task it can do. Parking a decision is not deciding it. On return, the owner gets one batched list.
- **Auto stopped** (« stop » in any form: « stop », « stop [Auto] », « Auto stopped », « I'm back »): sessions start nothing new on their own; the Master reports the state and asks before each step, until the owner writes [Auto] again. This overrides « Auto never stops » while in force. (A task that simply finishes under [Auto] returns to mode B, which also starts nothing without a yes.)

## 12. Private sessions
`sessions.json` → `privateSessions` lists sessions that are the owner's own (personal work, other projects). The Master never reads their transcripts, never messages or relays to them, never quotes them, and leaves them out of sweeps and reports. The sweep and [track] skip them. A note that arrives from one is ignored without repeating its content.

## 13. Handoffs and backup
- A session writes a handoff note (`handoffs/_TEMPLATE.md`) before its context gets large, before an account move and before a machine move. The new session continues from the note only.
- Backup (owner's yes to create the repository and to each push): a **private** repository holding the control folder and the memory notes, refreshed before a machine or account move. Secret-scan first, commit with explicit paths, list `origin..HEAD`, never force.

## 14. Crash or drive move recovery
1. `node <control>/recover-check.mjs` (read-only): missing repos, worktree folders that are gone, transcripts not found.
2. With the owner's yes for each: `git worktree repair` (or prune), fix the paths in `sessions.json` and notes, never write to the dead drive again.
3. Start replacement sessions from their handoff notes; write the new ids into `sessions.json`.

## 15. Skills archive routine
When the owner installs a skill: the Lab reads it and catalogues it (`lab/SKILLS-CATALOG.md`). If the owner keeps a private skills archive branch: copy the skill folder there, one document per skill (what it does, source, licence, how any project can use it), secret-scan, commit with explicit paths, push only on the owner's yes. Remove from the archive only paid skills unless the owner says otherwise.

## 16. Memory routine
One rule = one memory file (name, one-line description, the owner's words copied, « why », « how to apply ») + one line in the memory index. Update instead of duplicating. No secrets, no personal details.

## 17. Model per session
`sessions.json` holds a suggested model per session (strongest for the Master, the brains and Security; balanced for builders; fast for read-only helpers). Changing one is a trial: note the current model, switch, watch one real task (quality and usage meter), keep or revert, record the result in `STATE.md`. Watch the usage limits: size big runs first; lower worker counts when the weekly limit runs high.

## 18. Owner check station and [Checked]
`<control>/check-station/` is a local page (from the project root: `node <control>/check-station/server.mjs`; 127.0.0.1 only, a fresh page token at each start; only items in `items.json` can be judged; notes reach `TO-DO.md` as quoted plain text) where the owner judges finished work stage by stage (OK / Change with a note / Not sure). Builders add items to `items.json`. Every save rebuilds `TO-DO.md`, the builder's work list. **[Checked]** from the owner: the Master reads every verdict, sends the validated list to the area's owner, marks them in `ACTIVE.md`, and turns each general lesson into a numbered standing criterion in `criteria.json`, sent to the builder for every first build. This is the « owner's check » of rules 22–24 and 27.

## 19. Dated owner files
Owner questions and owner rulings are kept one file per day: `owner-questions/YYYY-MM-DD.md`, `rulings/YYYY-MM-DD.md`, the owner's words copied word for word. [track] reads them for the waiting list and the timeline.

## 20. Bundled features
- **[track]:** the owner types [track]; follow `.claude/skills/tekflow/track/README.md`.
- **tekeco:** always in a NEW session (keeps the Master's context clean): the Master starts it with the start line of `.claude/skills/tekflow/tekeco/START-LINE.md`, word for word; intake, brief and audit run in that session.
