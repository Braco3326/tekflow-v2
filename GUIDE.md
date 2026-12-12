# Tekflow guide (simple words)

Tekflow helps you run one project with several Claude chats ("sessions") without them mixing their work, tells you what the AI work costs, and gives you one calm page to see where things stand. You stay the boss: nothing goes public, costs money or gets deleted without your own words.

**Order of use:** 1 Tekflow first (sets up the team), 2 tekeco next (checks the cost), 3 [track] when you want the page.

---

## The three main features

### 1. Tekflow: the team of sessions
- **What it does:** looks at your project (reading only), then proposes a small team: a Master that sees everything, a technique adviser, a creative adviser, a Lab that tries new skills, and builders for each area. After your yes it writes their files: rules, role cards, start prompts, a board.
- **How to use it:** type `/tekflow` (or pick « 1 » the first time). Read the one-page proposal. Say yes, or what to change. Then open the Master with its start prompt.
- **Why it matters:** one chat per job keeps work clean; the Master keeps the true picture, so you ask one place « where are we? ».

### 2. tekeco: what the AI work costs
- **What it does:** a separate new session measures where tokens and time go and proposes fixes, each with its saving and its risk.
- **How to use it:** pick « 2 » or say « tekeco ». The Master starts the new session (or gives you one line to paste into a new chat). Answer at most 3 questions.
- **Why it matters:** usage limits run out for reasons you can't see from inside one chat. Running it in its own session keeps the Master's memory clean.

### 3. [track]: the calm page
- **What it does:** one private page: how many things wait for your word, the road of dated events since the start, what is nearly done, loose ends.
- **How to use it:** type `[track]`. The first time it asks 3 short questions (what counts as progress, where releases are noted, what waits on you), then reads git, your files and your own past messages in this project's chats. After that, each [track] only refreshes the figures. It opens as a private link, or as a file on your computer.
- **Why it matters:** you come back to the project in a minute, from real numbers, without waking any session.

---

## What comes with the team

| Feature | What it does | How to use it | Why it matters |
|---|---|---|---|
| **Cards** | The Master turns your request into a full work order for the right session and shows it to you. | Answer yes / edit / no. | Nothing starts that you did not see. |
| **[Auto]** | The Master runs one task alone; nobody waits for you; your questions are parked in today's `owner-questions/<date>.md` in the control folder. | `[Auto] <task>`. Say « stop » to take back the wheel. | Work keeps moving while you are away. |
| **Auto stopped** | After « stop », nothing new starts without your go. The Master always says which mode is on. | « stop » or « Auto stopped ». | You decide each step when you are back. |
| **Shared rules (version 2.0)** | 28 numbered rules every session follows (pushing and deploying need your words, no secrets, no machine paths, one release at a time…). Three are house choices you can switch off at install: no version shown in the product, no credit lines in commits, quiet audio. | Nothing to do; add your own rules at install. | Each rule exists because its absence caused a real problem. |
| **Board and archive** | `ACTIVE.md` says what is live, in progress, parked, on hold. Old work is archived, never deleted. | Read it any time. | Nobody builds on old work by mistake. |
| **Version ledger** | One row per public release, date and what changed. | Nothing to do. | You always know what is live, and no version number clutters the product. |
| **Check station** | A local page where you judge finished work stage by stage: OK, Change (with your note), Not sure. Your notes become the builder's to-do list. | From the project root: `node <control folder>/check-station/server.mjs` (for example `node _tekflow/check-station/server.mjs`); when done, tell the Master « [Checked] ». | Nothing reaches users before your check; your lessons become standing criteria. |
| **Questions batched** | Sessions settle technical questions themselves; you get only taste, money, public or legal questions, with a recommendation. | Answer the batch. | Fewer interruptions. |
| **Dated files** | Your answers and rulings are kept one file per day, in your exact words. | Nothing to do. | The timeline and the team can quote you correctly. |
| **Handoffs and backup** | Before a chat gets too long, or before you change account or computer, the session writes a handoff note. A private backup repository can keep the control files (only on your yes). | Say « handoff » or « back up ». | Nothing is lost when a chat or a machine ends. |
| **Crash recovery** | A read-only check lists broken paths, missing folders and lost session ids after a crash or a drive move. | Ask the Master « recovery check ». | You get back to work in minutes, safely. |
| **Private sessions** | Sessions you list as private are never read, messaged or quoted. | Tell the Master which ones. | Your own space stays yours. |
| **Model per session** | Each session gets a suggested model (strongest for the Master and advisers, cheaper for simple helpers). Changes are a trial you can undo. | Ask « try a cheaper model for X ». | Same quality, lower cost where it is safe. |
| **Lab and skills archive** | New skills are read and tried in the Lab before anyone uses them; a catalogue keeps the verdicts. | Hand the Lab a skill. `[New tool] <need>` asks for a new tool. | Untrusted tools can do anything; trying first protects the project. |
| **Memory routine** | One rule = one memory note plus one index line. | Nothing to do. | Rules survive new chats. |
| **Upgrade mode** | If the project already has a Master or control files, Tekflow adds only what is missing and never overwrites (new versions sit next to yours as `*.tekflow-new`). | `/tekflow upgrade`. | Your work and wording are kept. |

## Offered at install (each only on your yes)
| Option | What it does | Why it matters |
|---|---|---|
| **Block unused connectors (this project only)** | Hides account tools (mail, drive, design…) this project never uses. | Each one costs tokens in every message and can act in your name. Your other projects keep them. |
| **Commit path check** | Refuses a commit that contains a path from your computer (drive letters, your user folder). | Such paths leak your name and break on other machines. |
| **Skills Triggering** | Suggests the right skill before each request (for example debugging when you report a bug). Never touches your private sessions. Off with one file, undo with one command. | Sessions rarely start helpful skills on their own. |

## Checks you can run any time (from the project root)
- `node .claude/skills/tekflow/scripts/preflight.mjs`: are node, python (3.8 or newer) and git installed? Plain message if not, and the Python command for your machine; it never installs anything.
- `python3 .claude/skills/tekflow/check_skills.py` (Windows: `py -3 .claude/skills/tekflow/check_skills.py`): which helpful skills are installed, which are missing, how to get them (`REQUIRED-SKILLS.md`). It never downloads.
