# Running tekeco from Tekflow (option 2)

tekeco audits what the project's AI setup costs and where its workflow wastes work. It always runs in a **NEW session**, never in the Master's chat: the intake and the audit read a lot, and the Master's context must stay clean.

## The Master (or Claude on first use) does this
1. Say in one line what will happen and that it is read-only.
2. **With a session tool** (for example the desktop app's start-session tool): start one new session in the project root, titled `🧮 tekeco [Audit]`, whose brief is the start line below, copied word for word. Starting it needs the owner's yes.
3. **Without one:** give the owner the start line below and ask them to open a new Claude Code session in the project root and paste it.
4. The intake, the fitted brief and the audit all run in that new session: it is the « new session » of `tekeco/SKILL.md` step 4 and does not open another one. When it reports back (one line + a file path), read the report file and show the owner the top findings; every fix is a proposal for the owner's yes.

## Start line (paste as is)
> Run the tekeco skill on this project. Its instructions are in the Tekflow skill folder: `.claude/skills/tekflow/tekeco/SKILL.md` and `.claude/skills/tekflow/tekeco/template.md`. You are the new session it asks for: do the read-only intake, ask me at most 3 questions, write the fitted brief and show it to me in full, then run the audit here, in this session, after my go. Change nothing: every fix is a proposal. Never read sessions on Tekflow's private list (`sessions.json` in the control folder → privateSessions). When done, report to the Master in one line plus the report's file path.

`tekeco/SKILL.md` and `tekeco/template.md` are the audit's recipe, bundled with one added note (SKILL.md step 4: the Tekflow case).
