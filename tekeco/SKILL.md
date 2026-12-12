---
name: tekeco
description: Use when someone wants to know what their AI setup costs, why usage limits run out, what is wasted, or what is wrong in their multi-agent or multi-session workflow — "token economy", "audit our AI costs", "why do we hit limits", "economise tokens without losing quality", "bilan on the AI system", "review our agent workflow". Works on any Claude Code project, with one or many sessions.
---

# Tekeco: AI economy and workflow audit, fitted to the project

## Core principle
A generic audit prompt measures generic things. Tekeco first **reads the project** (its sessions, rules, hooks, connectors, private areas and delivery flow), then writes an audit brief whose every section names that project's own facts. The audit itself is then run by a fresh session, usually on the strongest model.

## The recipe: what you produce
1. **Intake (you do this, read-only, cheaply).** Fill every slot of `template.md`'s PROFILE from the project, not from the user:
   - **Sessions:** `list_sessions` (titles, roles, models, how long-lived).
   - **Rules that shape token use:** CLAUDE.md, the memory index, role cards and briefs. Look for relays, quoting rules, gates, auto modes and worker counts.
   - **Settings and hooks:** `.claude/settings.json` at project and user level. Note every hook that injects text, and every plugin start-up hook.
   - **Context weight:** `get_usage` on this session gives the per-turn categories (MCP tools, system tools, skills, memory). Record the plan and its limit windows.
   - **Transcripts:** the folder under `~/.claude/projects/`, its size, the file count, and which folders belong to other drives or other accounts.
   - **Private areas:** sessions, folders and files the user has ruled off-limits; check the memory for such rules.
   - **Other work:** sessions in the same folder that are not this project (hobbies, other products).
   - **Delivery flow:** the chain from idea to live, as the role cards and briefs describe it (build → test → human check → security gate → approval → deploy → record).
2. **Ask the user only what intake cannot settle,** in one message, at most 3 questions. Typical ones:
   - Which areas are private?
   - What does « cost » mean to you: limits, money, or both?
   - Is any spending your deliberate choice and so not a finding?
3. **Write the brief** from `template.md`. Fill every PROFILE slot, and keep every INVARIANT block word for word. Save it in the project, for example `briefs/YYYY-MM-DD-tekeco-audit.md`. Show it to the user in full.
4. **Hand it over to run.** The user starts a new session on the model they choose and pastes the brief. If you can start sessions yourself, offer to.
   **Tekflow case:** if this session was itself started from Tekflow's start line (`tekeco/START-LINE.md`), it already is that new session: after the user's go on the brief, run the audit here and do not open another session.

## Invariants: what a fitted brief must keep, and why

| Invariant | What goes wrong without it |
|---|---|
| Count each answer once, by message or request id; include subagent files | resumed or forked sessions re-save history, so totals are double-counted |
| Weight tokens by type and model; calibrate only forward with `get_usage` snapshots; label limit shares « estimate » | raw tokens are not limits, and `get_usage` has no history |
| Numbers only by default; read text only from confirmed project sessions | « don't read the private session » can't be enforced while streaming every file |
| Never print secrets; scripts never print raw message text | transcripts hold keys and tokens |
| Read-only; every fix is a proposal | an audit that edits settings breaks the thing it measures |
| A spending cap for the audit itself, plus a progress file saved after each step | the audit eats the limit it is auditing, and an automatic context reset loses findings |
| Questions to sessions last, at most 3, « question only, no work » | every question wakes a session with its whole history |
| Tag other work apart | hobby sessions would be counted as project waste |
| The long-lived coordinator gets no special treatment | the session that writes the rules is often the biggest cost |
| An independent delivery-flow audit: real flow vs documented flow, send-back rates, late checks, human bottlenecks | token fixes miss process rework, which is often the larger waste |
| Each fix carries its saving, quality risk, effort, approver, before/after number and one-week trial; anything that would lower quality is listed apart as « trade-offs you may choose » | « savings » that silently cut quality |
| A report file, plus a private page, plus a one-line hand-back to the coordinator | a report left only in a chat reply is lost on compaction |

## Quick reference
- Intake is cheap: listings, sizes and `get_usage`. Never read whole transcripts during intake.
- Skills to name in the brief, when installed: `expert-council`, `deep-scan`, `superpowers:systematic-debugging`, `superpowers:dispatching-parallel-agents` (cheaper model for counting), `superpowers:verification-before-completion`, `superpowers:requesting-code-review`, `superpowers:diagnosing-superpowers`, `dataviz`, `humanizer`, and `claude-api` for model and caching facts.
- One project = one fitted brief. When the project changes a lot, run the intake again; don't reuse an old brief.

## Common mistakes
- Writing the brief straight from the user's words, with no intake: the brief comes out generic and misses the project's own relays, hooks and private areas.
- Dropping an invariant to make the brief shorter. Shorten the PROFILE descriptions instead.
- Letting the audit message every session « for context ».
- Reporting deliberate spending as waste.
- Inventing the user's quote or reasons when filling the brief. A quote is copied, or left out.
