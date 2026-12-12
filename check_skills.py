"""Which of the skills Tekflow uses are installed? Reports installed / missing and how to install. Never downloads.

Usage:  python3 check_skills.py [--project <root>] [--home <home folder>] [--listed name,name]     (Windows: py -3)
  --listed  skills the session sees in its own skill list (some are provided by the app and have no folder on disk).
  The Claude folder is $CLAUDE_CONFIG_DIR when set, else <home>/.claude.
Exit code is always 0: a missing skill only lowers quality, it never blocks Tekflow. See REQUIRED-SKILLS.md.
"""
import json
import os
import sys
from pathlib import Path

NEEDED = [
    {"name": "superpowers", "adds": "plans, test-first building, debugging, verification before « done », code review", "kind": "plugin"},
    {"name": "expert-council", "adds": "a 3-expert panel for architecture and trade-off decisions", "kind": "skill"},
    {"name": "deep-scan", "adds": "multi-pass gap hunt before calling a big piece of work complete", "kind": "skill"},
    {"name": "humanizer", "adds": "rewrites AI-sounding copy so it reads like the owner", "kind": "skill"},
    {"name": "impeccable", "adds": "design critique and polish for pages and app screens", "kind": "skill"},
    {"name": "dataviz", "adds": "clear, accessible charts and stat tiles ([track], tekeco report pages)", "kind": "skill"},
    {"name": "svg-animation", "adds": "drawn-on lines and animated icons ([track] road, small UI motion)", "kind": "skill"},
    {"name": "micro-interaction", "adds": "hover, press and toggle feedback on interfaces", "kind": "skill"},
]
HINT = {
    "plugin": "In Claude Code: /plugin, open the official marketplace, install it. Then start a new session.",
    "skill": "Install it yourself from its official source (its author's repository or a plugin marketplace), after the Lab has read it. Then start a new session.",
}


def claude_dir(home):
    return Path(os.environ["CLAUDE_CONFIG_DIR"]) if os.environ.get("CLAUDE_CONFIG_DIR") else Path(home) / ".claude"


def find_skill(name, home, project):
    home, project = Path(home), Path(project) if project else None
    cdir = claude_dir(home)
    plugins = cdir / "plugins"
    if name == "superpowers":
        try:
            keys = json.loads((plugins / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins", {})
            if any(k.split("@")[0] == name for k in keys):
                return "plugin (installed_plugins.json)"
        except Exception:
            pass
        return "plugin (cache)" if any((plugins / "cache").glob(f"*/{name}")) else None
    if project and (project / ".claude" / "skills" / name / "SKILL.md").exists():
        return "project skills folder"
    if (cdir / "skills" / name / "SKILL.md").exists():
        return "user skills folder"
    if (plugins / "cache").is_dir():
        for p in (plugins / "cache").rglob(f"skills/{name}/SKILL.md"):
            return f"plugin ({p.relative_to(plugins / 'cache').parts[0]})"
    return None


def report(home, project, listed=()):
    out = []
    for s in NEEDED:
        where = find_skill(s["name"], home, project)
        status = "installed" if where else ("listed by the app" if s["name"] in listed else "missing")
        out.append({**s, "status": status, "where": where})
    return out


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    def opt(k):
        if k not in argv:
            return None
        i = argv.index(k) + 1
        return argv[i] if i < len(argv) and not argv[i].startswith("--") else None
    home, project = Path(opt("--home") or Path.home()), Path(opt("--project") or ".").resolve()
    listed = {x.strip() for x in (opt("--listed") or "").split(",") if x.strip()}
    rows = report(home, project, listed)
    print("Skills Tekflow uses (this check reads folders only; it never downloads):")
    for r in rows:
        print(f"- {r['name']}: {r['status']}{' (' + r['where'] + ')' if r['where'] else ''}. Adds: {r['adds']}.")
    miss = [r for r in rows if r["status"] == "missing"]
    if miss:
        print(f"\n{len(miss)} missing. Tekflow still works; those steps are done without them. To install:")
        for r in miss:
            print(f"- {r['name']}: {HINT[r['kind']]}")
    else:
        print("\nAll present.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
