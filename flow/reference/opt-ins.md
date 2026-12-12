# Opt-ins offered at install (each needs the owner's yes)

Offer all three in one question, each with its reason, after the build. Install only those the owner says yes to. Without `--yes` every command only says what it would do.

| Opt-in | What it does | Why it matters | Install (after the yes) | Undo |
|---|---|---|---|---|
| **Connector deny rules** | Hides account connectors this project never uses (mail, drive, design, hosting…) from its sessions, through `permissions.deny` in the **project** settings (`<root>/.claude/settings.json`). Never account-wide: the owner may use them in other projects. | Every connected tool loads its description into every turn of every session; unused ones cost tokens and act as the owner if misused. | List the `mcp__<id>` server prefixes you see in your own tool list that the owner names as unused, then `node "<skill>/flow/scripts/optin.mjs" connectors --project "<root>" --ids <id,id> --yes` | Remove the line from `permissions.deny` (backup: `settings.json.before-tekflow`). |
| **Pre-commit path check** | Refuses a commit whose added lines hold a machine path (drive letters, user folders, home folders, the user name). | Machine paths leak the owner's name and break on other machines; once pushed they stay in history. | `node "<skill>/flow/scripts/optin.mjs" pre-commit --project "<root>" --yes` (needs git; an existing hook is kept, the new one written as `pre-commit.tekflow-new`) | Delete `.git/hooks/pre-commit` (owner's yes). |
| **Skills Triggering** | Before each prompt, suggests at most 2 installed skills that fit (debugging for a bug, verification before « done »…). | Sessions rarely start a skill on their own; a written rule was not enough. | Fill `<control>/hooks/skills-triggering/cards.json` (`sessions`: session id → card). Then `node "<skill>/flow/scripts/optin.mjs" skills-triggering --project "<root>" --control <control dir> --yes` | Instant off: create `OFF` in that folder. Full undo: `node <control>/hooks/skills-triggering/undo.mjs`. |

Notes
- Settings changes apply to **new** sessions. Say so.
- Before switching on Skills Triggering, take a checkpoint: copy `.claude/settings.json` and the role cards into `_ARCHIVE/checkpoint-skills-triggering-<date>/`, so the owner can compare the workflow before and after.
- Never edit the user-level `~/.claude/settings.json`: the installers refuse it.
