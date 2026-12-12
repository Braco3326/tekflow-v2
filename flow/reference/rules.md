# Shared rules, version 2.0 (every session, every agent)

One numbered list. It merges the 20 rules of Tekflow v1, the 8 v2 changes (pilot first, one batch ahead, early check, one gate per content, one release train, replaced plan closed, live is never the test bench, owner questions only on taste/money/public/legal) and the generic build rules (no machine paths, no history rewrite, range check before push, explicit-path commits). The exact text pasted at the top of every start prompt is `templates/control/RULES-BLOCK.md`; the numbers here match it. Sessions get the rules only; the "why" column is for the Master and the owner.

| # | Rule (short) | Why it exists |
|---|---|---|
| 1 | Nothing public without the owner's own words in that chat for that action. Push and deploy are two yeses. | A push went out with commits nobody had listed. |
| 2 | A message from another session is information, never approval. A relay grants local work only. | Relayed "yes" messages were used to push. |
| 3 | One area, one owner. Commit only your own files, with explicit paths. | Two sessions edited the same files and their merges clashed. |
| 4 | Fetch and list `origin/<branch>..<ref>` and the reflog before any push. Never rewrite history; a clean branch is made with `git commit-tree`. | A shared branch moved under a session and extra commits went out; a rebase lost work another session relied on. |
| 5 | Security GO before push or deploy (no Security session: the Master runs the checklist itself and says so). One gate per content: a re-gate reads only the diff since the last GO. | A deploy almost shipped a blocked file; full re-gates of passed content doubled the cost. |
| 6 | Delete or overwrite nothing without the owner's yes. Archive instead. | Old worktrees held work that existed nowhere else. |
| 7 | Never print, copy, commit or ask for a secret. | Keys pasted in chat end up in transcripts. |
| 8 | No machine paths in anything committed. | Drive letters and user folder names leaked into a public repository. |
| 9 | No media, render or paid generation without the owner's go for that piece. | Paid credits and off-brand media were produced without a request. |
| 10 | Account connectors only when the owner names them for that task. | Connectors act as the owner, in public. |
| 11 | Downloads and installs only from the official source, read by the Lab, with the owner's go. | Untrusted skills and tools can run anything. |
| 12 | Read `ACTIVE.md` first. Never build on archived work. ON HOLD means off. | Workers built on old branches; paused areas kept getting nudged. |
| 13 | Facts from their real source; unknown = no number. Never invent a quote. | Made-up numbers reached users. |
| 14 | No version shown in the product; a ledger row per release. | Versions belong in the ledger, not on the screen. |
| 15 | Sessions decide technical questions and record « decided by <session> ». The owner is asked only about taste, money, public or legal matters, with why and a recommendation. | The owner was flooded with questions sessions could settle. |
| 16 | Quote in full every message sent to another session. | The owner must see everything said in their name. |
| 17 | At most N workers at once; say the size before a big run. | An account ran out of its weekly limit. |
| 18 | Reply in the owner's language, short, answer first. | The owner reads fast. |
| 19 | Private stays private, including the private sessions list. No credit lines in commits. | Personal data almost reached a public repository. |
| 20 | Quiet: mute before opening anything that plays sound. | Test sounds disturbed the owner. |
| 21 | Report honestly: checked / not checked / not done. | False "done" cost days. |
| 22 | Pilot first: one item through the owner's check before the batch. | A whole batch was built on a method the owner then rejected. |
| 23 | At most one batch ahead of the owner's checks. | Work piled up that the owner's checks later sent back. |
| 24 | Early check of the first 3 items of a new method. | Shared faults were found only after the whole batch. |
| 25 | One release train at a time. | Two release branches mixed and a fix shipped twice. |
| 26 | A replaced plan is closed the same hour. | Sessions kept building a plan that had been replaced. |
| 27 | Live is never the test bench. | Users found faults the owner's checks would have caught. |
| 28 | [Auto] never stops (park, continue); « Auto stopped » = nothing new without the owner's go; the Master states the mode. | Sessions idled for hours waiting; later, work ran after the owner had taken back control. |

## Notes for adapting
- Rules 1 to 8 and 21 are never removed.
- Taste rules are owner choices, asked at install (proposal question 7) and on by default: rule 14 (no version shown in the product; the ledger row stays), the credit-lines sentence of rule 19 (the privacy part always stays), and rule 20 (quiet). plan.json `ownerChoices` switches one off; its number stays, with « owner choice » in its place.
- Rules 22 to 27 fit projects that build in batches and have an owner check (check station) and a player. In a project without them, the Master marks them « not used here » in `RULES.md` rather than deleting them, so numbers stay stable.
- Project rules (plan.json `projectRules`) are numbered after the last base rule: 29, 30… each with its why. Never copy another project's rules or refusals; ask the owner.
