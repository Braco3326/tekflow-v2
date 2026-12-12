# How Tekflow works (the simple guide)

## The picture
Think of a small studio:
- **The Master 🧭** is the studio manager. It watches every desk, knows what is done and what is stuck, and turns your requests into clear work orders for the right person. It does not do the specialists' work itself.
- **The workers** each sit at their own desk with one job: the app, the data, the website, the content, the 3D, the tests. Each desk has its own small helpers (agents) for checks and research.
- **The two brains** are the advisers everyone can ask:
  - **🧠 Technique Brain:** the facts, technical decisions, and what is right or wrong.
  - **🎨 Creative Brain:** look, words, feeling and taste.
  They give directions. The workers build.
- **The Lab 🧪** is where new skills and methods are tried before anyone uses them on the real work. It gives a verdict, « usable » or « not usable », with the reasons.
- **The guards:**
  - **🛡️ Security** checks for leaks before anything goes public.
  - **🎮 Player** uses the product like a real user and reports what breaks.

You are the owner. You give the yeses. Nobody publishes, spends money or deletes anything without your own words.

## A normal day
1. You tell the Master what you want, in your own words, in any language.
2. The Master checks the real state of the project. It then writes a **card**: who gets the work, why, the full brief, the skills to use, the checks before « done ». It shows you the card.
3. You answer **yes**, **edit** or **no**. On yes, the Master sends the brief to that session and logs it.
4. The session does the work on its own branch or in its own folder. It uses its agents, then reports back with what changed and what is not checked yet.
5. Before anything goes public, Security gives **GO**, **GO with notes** or **NO-GO** (with no Security session, the Master runs the same checklist itself and says so). You then say « push » and, separately, « deploy », in that session's own chat.
6. Every release gets a row in the version ledger. The Master updates the board of what is live and what is in progress.

## Working without watching ([Auto]) and taking back the wheel
Write **[Auto]** with a task, and the Master runs that task alone until it is done. It writes and sends the briefs without asking, keeps every session moving, and parks questions for you instead of waiting (nothing stops to wait for you). [Auto] covers local work only: editing, committing, testing and reviewing. It never covers pushing, deploying, deleting, paying, rendering, or decisions that are yours.
Say « stop » (any form: « stop », « stop [Auto] », « Auto stopped »): from then on nothing new starts without your go, until you write [Auto] again. Questions parked while you were away are in today's `{{CONTROL_DIR}}/owner-questions/<date>.md`. The Master always tells you which mode is on.

## Names
Every session title is `<emoji> <Name> [<Role>]`, so you can find it at a glance, for example: `🧭 Master [Control tower]`, `🧠 <Prefix>Brain [Technique]`, `🎨 CreativeBrain [Creative]`, `🧪 <Prefix>Lab [Lab]`, `🏗️ <Prefix>Builder [App]`, `🗄️ <Prefix>Data [Data]`, `🛡️ <Prefix>Security [Security]`, `🎮 <Prefix>Player [Player]`. Your project's exact list is in `ROLES.md`. One emoji means one role, and it never changes.

## The board and the archive
- **`ACTIVE.md`** is the board. It lists what is LIVE (public now), ACTIVE (being worked on) and PARKED (stopped, coming back). Every session reads it before starting work.
- **`_ARCHIVE/`** keeps everything old: old branches (renamed `archive/<date>/…` and tagged), old reports, old folders. Nothing is deleted, only moved. Workers never build on archived things, which stops old work from mixing with new work.
- **`LEDGER.md`** gives every public version a row: date, what changed, which commit. The version is never shown on the product itself.

## Questions
Sessions decide technical questions themselves and write down why. You only get asked about:
- **taste:** how it looks or sounds;
- **money:** anything paid;
- **public:** anything others will see;
- **legal or privacy.**

The Master batches these questions, each with a recommendation, so you answer several at once.

## Messages between sessions
Sessions talk through the Master, or directly when the Master allows it. Every message one session sends to another is shown to you in full. A message from another session is never your approval. Only your own words count.

## Your checks
The **check station** is a small page on your computer (from the project root: `node {{CONTROL_DIR}}/check-station/server.mjs`). For each finished piece you choose OK, Change (with your note) or Not sure, stage by stage. Your notes become the builder's to-do list. When you are done, tell the Master **[Checked]**: it sends the validated list on and turns your general lessons into standing criteria.

## The page and the audit
- **[track]** gives you one private page: what waits for your word, the road so far, what is nearly done.
- **tekeco** audits what the AI work costs; it always runs in a new session.

## What you need to do
- Answer the cards.
- Give the push and deploy yeses yourself, in the right session's chat.
- Install new skills through the Lab, so they are tried first.
- Say « stop » when you want to drive again: nothing new starts without your go until you write [Auto].

## If something feels off
Ask the Master « where are we? ». It answers with:
- the status in one line;
- what is done (live, pushed, or local only);
- what is blocked, and on whom;
- the risks it noticed;
- its next recommended move.

It says how fresh each fact is.
