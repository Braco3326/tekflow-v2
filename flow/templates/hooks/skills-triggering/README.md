# Skills Triggering (opt-in)

What: before each prompt, a small local script suggests at most 2 installed skills that fit the request (for example systematic debugging when the owner reports a bug). A suggestion only: it grants nothing.
Why: sessions rarely start a skill on their own; a written rule was not enough.
On: only with the owner's yes, via `node <skill>/flow/scripts/optin.mjs skills-triggering --project <root> --control {{CONTROL_DIR}} --yes`.
Off at once: create a file named `OFF` in this folder. Undo: `node undo.mjs`. Usage log: `usage.csv` (never the prompt text).
Cards: `cards.json` (one card per role; `sessions` maps session ids to cards; `privateSessions` are never touched).
