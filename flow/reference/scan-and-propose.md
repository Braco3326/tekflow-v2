# From scan to proposal

## 1. Read the scan
`scan-project.mjs` gives facts (`counts`, `frameworks`, `backend`, `auth`, `payments`, `deploy`, `tests`, `repos`, `claudeSetup`, `riskyFileNames`, `controlSystem`, `firstUse`) and `proposed` (archetypes with evidence; `required: true` on Security once a git remote exists). Treat `proposed` as a first draft:
- **Drop** a proposed session if the evidence is thin, for example a single test image, which does not make an Assets session.
- **Merge** two thin areas into one session. For example, a small site and a small app can share one Builder. Give that session two "owns" lines.
- **Split** an area only when two people would naturally do the work, or when two parts deploy separately.
- **Check the README and the docs:** the project's purpose often shows a role the files do not, such as content or a player.
- **Keep the four fixed sessions** (Master, Technique Brain, Creative Brain, Lab).
- **Security once a git remote exists.** Rule 5 needs a Security GO before every push. Propose a Security session; if the owner does not want one, set `"securityByMaster": true` in plan.json: the Master then runs the Security checklist itself before each push or deploy and says so (the scaffolder refuses a plan with a remote, no Security session and no `securityByMaster`).
- **Suggest a model per session** from the scan's hint (strongest / balanced / fast) and say it is a trial the owner can revert.

## 2. Map paths to owners
For every top-level folder (and important sub-folders), say which session owns it. This becomes `ownership` in `sessions.json`, so the sweep can flag out-of-role edits. Files every session touches (entry files, `package.json`, lockfiles) go in `sharedFiles`.

## 3. The proposal (show this to the owner)
Use plain words: no "orchestration", "archetype" or "scaffold". Write « helpers » for agents.

```
## Your project as I understand it
<3–5 lines: what it is, who uses it, where it lives, what is public.>

## The team I propose (<N> sessions)
| Session | What it does | Why your project needs it | Never does |
|---|---|---|---|
| 🧭 Master | Watches everything, writes the work orders, keeps the board | always | the specialists' work |
| 🧠 <P>Brain | Technical facts and decisions | <evidence> | builds features |
| 🎨 CreativeBrain | Look, words, feeling; reviews before release | <evidence> | edits code, makes paid media |
| 🧪 <P>Lab | Tries new skills before anyone uses them | always | installs untrusted things |
| … | … | <evidence from the scan> | … |

## Their helpers
- 🏗️ <P>Builder: implementer, test-writer, code-reviewer
- …

## The rules that protect you (the 6 most important)
1. Nothing goes public without your own words, in that session's chat. Pushing and deploying are two separate yeses.
2. A session's message is never your approval.
3. One area, one owner. Nobody edits someone else's files.
4. Security checks every push and deploy first.
5. Nothing is deleted. Old work goes to the archive.
6. Sessions decide technical questions themselves and ask you only about taste, money, public or legal matters.

## Files I will create
<control folder path>: MASTER-PROMPT.md, RULES.md, ROLES.md, STATE.md, ACTIVE.md, LEDGER.md, owner-questions (+ one file per day), rulings/, sessions.json, sweep.mjs, recover-check.mjs, roles/, start-prompts/, briefs/, handoffs/, _ARCHIVE/, lab/, brain/, check-station/, hooks/ (off), HOW-IT-WORKS.md
<project>/: tekflow.config.json, CLAUDE.md (a short pointer; yours is kept if it exists)
<project>/.claude/agents/: <N> helper files

## Questions for you (my recommendation first)
1. Name prefix: "<P>" (gives <P>Brain, <P>Data, …)?
2. Language: I reply in <x>; text for your users in <y>?
3. Anything on hold for now?
4. Who may release (push and deploy, always with your yes): <the Builder>?
5. At most <2> helpers working at once (cost)?
6. <project-specific: e.g. which branch is production?>
7. House choices (each on by default; say « off » to drop one): no version number shown in the product; no co-author or model credit lines in commits; sessions mute audio and never play sound aloud.

(Mark anything the scan only guessed, e.g. « I think there is a login system — right? ».)

Say yes to build it, or tell me what to change.
```

## 4. plan.json (written after the owner's yes)
`root` is the absolute project root (only the scaffolder reads it; files it writes use paths relative to the root). Every other path may be relative to `root`.
```json
{
  "project": "My Project",
  "prefix": "My",
  "root": "<absolute path of the project root>",
  "controlDir": "_tekflow",
  "agentsDir": ".claude/agents",
  "ownerLang": "English",
  "copyLang": "French",
  "maxWorkers": 2,
  "onHold": [],
  "live": { "url": "https://example.com", "repo": ".", "ref": "origin/main" },
  "repos": [ { "name": "main", "path": ".", "owner": "builder" } ],
  "sessions": [
    { "key": "master", "archetype": "master", "name": "Master" },
    { "key": "brain", "archetype": "brain-technique", "name": "MyBrain" },
    { "key": "creative", "archetype": "brain-creative", "name": "CreativeBrain" },
    { "key": "lab", "archetype": "lab", "name": "MyLab", "role": "Lab" },
    {
      "key": "builder", "archetype": "builder", "name": "MyBuilder", "role": "App",
      "area": "the app in src/",
      "owns": ["src/** except src/db/", "LEDGER.md", "the deploy steps"],
      "notJob": ["database schema", "marketing"],
      "paths": ["src"],
      "skills": ["superpowers:test-driven-development"],
      "agents": ["implementer", "test-writer", "code-reviewer"],
      "model": "balanced"
    }
  ],
  "ownership": [ { "prefix": "src/db/", "owner": "data" }, { "prefix": "src/", "owner": "builder" } ],
  "sharedFiles": ["package.json", "package-lock.json"],
  "projectRules": ["Every price comes from the supplier sheet; unknown = no price shown."],
  "ownerChoices": { "noVersionInProduct": true, "noCreditLines": true, "quietAudio": true },
  "securityByMaster": false
}
```

How the fields are read:
- `emoji`, `role` and `model` are optional. If left out, they default to the archetype's (model: strongest for master, brains and security; fast for verify; balanced otherwise).
- `agents` lists helper kinds from `templates/agents/agents.json`. If left out, the session gets its archetype's default helpers.
- `ownership` is matched by the first prefix that fits, so put the more specific prefixes first.
- `transcriptDir` is optional: the sweep and [track] derive this project's transcript folder from its path (see `track/README.md`).
- Project rules are numbered after the base rules (29, 30…).
- `ownerChoices` (optional, each defaults to `true`): the three house rules asked in question 7. `false` keeps the rule number and writes « owner choice » in its place (rules 14, 19, 20), so numbers stay stable.
- `securityByMaster` (optional): only when the project has a git remote and the owner wants no Security session; the Master runs the Security checklist itself.

## 5. Upgrade mode (an earlier Tekflow or another Master system)
Map what exists before proposing anything:

| Found | Tekflow piece | Usual action |
|---|---|---|
| a master/control prompt | `MASTER-PROMPT.md` | keep the owner's; offer the v2 sections it lacks (modes, [track], tekeco in a new session, private sessions, handoffs, recovery, memory routine) as a `*.tekflow-new` to compare |
| a state or status file | `STATE.md` | keep; add the « Current mode » line |
| a roles / who-does-what file | `ROLES.md` | keep |
| a session list with ids | `sessions.json` | keep; add `privateSessions`, `model`, `projectRoot` |
| a briefs folder | `briefs/` | keep |
| a rules file | `RULES.md` | compare with rules v2.0; propose the missing numbers only |
| a release log | `LEDGER.md` | keep; [track] reads it |
| nothing for: board, archive, check station, handoffs, day files, lab | the matching template | propose as new |

Then set `controlDir` to the existing folder and run the scaffolder: new pieces are written, and every existing file that differs gets a `*.tekflow-new` beside it. Tell the owner which files to compare.
