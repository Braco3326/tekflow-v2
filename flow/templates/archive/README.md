# {{PROJECT}} archive: rules

Created {{DATE}} by Tekflow. Purpose: keep everything old so the team knows which versions it worked on, and keep old work out of the way so no worker mixes it with current work.

## The four states
Every branch, worktree, report or folder is in exactly one state. `../ACTIVE.md` lists everything that is not archived.

| State | Meaning | Where it lives |
|---|---|---|
| **LIVE** | Public right now | the production branch; `../LEDGER.md` |
| **ACTIVE** | Work in progress for the current goal | its normal place, listed in `ACTIVE.md` |
| **PARKED** | Stopped but meant to come back | its normal place, in `ACTIVE.md` under Parked, with why and what restarts it |
| **ARCHIVED** | Finished, merged, replaced or abandoned; history only | this folder for files; `archive/` names in git |

## How things are archived
1. **Nothing is deleted.** Archiving is moving or renaming. Deleting anything needs the owner's own yes.
2. **Files and reports** move to `_ARCHIVE/<kind>/<YYYY-MM>/<original name>` (kind: reports, projects, tools, notes). References to the old path are rewritten in the same step and logged in `move-log-<date>.txt`.
3. **Git branches:** first tag `archive/<branch>` on the tip (local only, never pushed, never `git push --tags`); then rename to `archive/<YYYY-MM-DD>/<branch>`. Branches on the remote are renamed locally only; the remote copy changes only on the owner's go.
4. **Worktree folders** of archived branches are removed only with the owner's yes, after saving uncommitted work as patches in `_ARCHIVE/worktrees/<date>/`.
5. **One row per move** in `ARCHIVE-INDEX.md`.
6. **Only the Master archives.** A worker that thinks something is old asks the Master.

## Rules for every worker
- Start from `ACTIVE.md`; build only on LIVE or ACTIVE items.
- Never base work on an `archive/` branch or an `_ARCHIVE` file. Never copy code or numbers from them without naming the archived source and getting the Master's OK.
- The archive is read-only.
- « What did we do before? » → `ARCHIVE-INDEX.md` and `LEDGER.md`, not old chats.
