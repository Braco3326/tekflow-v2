# Skills Tekflow uses (list + check)

Tekflow works without them; each one makes a step better. Check what is installed (reads folders only, never downloads):

```
python3 .claude/skills/tekflow/check_skills.py --project . --listed <skills the session sees in its own skill list>
```
Run it from the project root. On Windows use `py -3` instead of `python3` (preflight prints the right command). The Claude folder is `$CLAUDE_CONFIG_DIR` when set, else `~/.claude`.

| Skill | What it adds to Tekflow | Used by |
|---|---|---|
| **superpowers** (plugin) | plans, test-first building, systematic debugging, verification before « done », code review | builders, the Master's briefs |
| **expert-council** | a 3-expert panel for architecture and trade-off decisions | 🧠 Technique Brain, the Master |
| **deep-scan** | a multi-pass gap hunt before calling big work complete | the Master, the Lab, final checks |
| **humanizer** | rewrites AI-sounding copy so it reads like the owner | 🎨 Creative Brain, content |
| **impeccable** | design critique and polish for pages and app screens | 🎨 Creative Brain, builders |
| **dataviz** | clear, accessible charts and stat tiles | [track], tekeco report pages |
| **svg-animation** | drawn-on lines and animated icons | [track] road, small UI motion |
| **micro-interaction** | hover, press and toggle feedback | builders of interfaces |

## Installing a missing one
- Tekflow never installs or downloads anything. The owner installs, from the official source only, after the Lab has read it (rule 11).
- Plugins: in Claude Code, `/plugin`, open the official marketplace, install. Skills: from the author's repository or a plugin marketplace, into `~/.claude/skills/<name>/` (user) or `<project>/.claude/skills/<name>/` (project).
- Some skills are provided by the app and have no folder on disk: pass them with `--listed` so they count as present.
- Start a new session after installing; skills load at session start.
