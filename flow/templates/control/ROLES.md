# {{PROJECT}}: who does what (session roles)

Written {{DATE}} by Tekflow from the scan and the owner's answers. Rule of thumb: **one area, one owner.** Any session may read anything; an area changes only through its owner (a brief via the Master), except where "shared" is written. When a role changes, the Master updates this file first.

{{ROLES_SECTIONS}}

## Outside the Master's control
- 👤 Private sessions (`sessions.json`, privateSessions): never read, never messaged, never quoted, left out of every report.

## Shared areas and their rules
| Area | Rule |
|---|---|
| Production branch `{{LIVE_REF}}` | One deploy at a time. The deploy must contain what is live (`git merge-base --is-ancestor`). Security gate, owner push yes, owner deploy yes, ledger row, no version shown. |
| Shared files: {{SHARED_FILES}} | Touched by several sessions. Change only what your role needs, in small commits; list them in your report. |
| Public repos | Nothing public without the owner's word; list `origin/<branch>..HEAD` before any push. |

## Routing: where a request goes
| If the owner asks about… | Send it to |
|---|---|
{{ROUTING_TABLE}}
| where things stand, what is off track, which session does what | 🧭 Master |
