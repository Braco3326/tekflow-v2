# Changelog

## 2.0.0
- One skill, three features: Tekflow (the multi-session system), tekeco (AI cost and workflow audit, bundled unchanged) and [track] (the calm progress page, now generic).
- First use: a short explanation and three options in the recommended order; nothing is written before the owner picks.
- Rules: one numbered list, version 2.0 (v1's 20 rules, the 8 v2 changes, generic build rules, the two [Auto] states).
- Master prompt: current mode, [track], tekeco in a new session, private sessions list, handoffs and backup, crash and drive-move recovery, skills archive routine, memory routine, model per session, [Checked].
- New in the control folder: owner check station, handoff template, one-file-per-day owner questions and rulings, recovery check, opt-in hooks.
- Opt-ins offered at install with their reasons: connector deny rules (project settings only), pre-commit machine-path check, Skills Triggering.
- Preflight (node, python, git) and the skills check (list + check, never downloads).
- Upgrade mode recognises an earlier Tekflow and other Master/control systems; proposes only missing pieces; never overwrites (`*.tekflow-new`).
- Files written into a project use paths relative to its root.
- Removed: the visual plan / mind map page.

## 1.0.0
- The multi-session system: scan, proposal, build on yes, start sessions; roles catalogue, rules, protocols, sweep.
