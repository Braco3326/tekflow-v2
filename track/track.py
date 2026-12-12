"""[track] for any project: a calm progress page fed by files, git and the owner's own words.

Usage (from the project root, or pass --project). Python: python3 (Windows: py -3).
  python3 <skill>/track/track.py init    [--project P] [--answers-file answers.json]
  python3 <skill>/track/track.py refresh [--project P] [--usage-file usage.json]
  answers.json: {"progress":{...},"releases":{...},"waiting":{...}}   usage.json: [{"label":"of this 5-hour window","value":28}]
  (--answers '<json>' and --usage '<json>' also work, but quoting JSON breaks in PowerShell and cmd: prefer the files.)

init   : first run. Creates <control>/track/ (control = Tekflow's folder, else _tekflow/), its private/ folder
         (git-ignored), track.config.json, narrative.json, the page, then backfills TIMELINE.md from git, dated
         control files and this project's transcripts (owner lines only, kept verbatim in private/quotes.json).
refresh: every later [track]. New snapshot, new timeline lines (append-only), data.json and track.html rebuilt.

Reads only; wakes no session; never pushes or downloads. A source that cannot be read gives null ("unknown").
Never prints transcript text or secrets: quotes go to private/quotes.json only.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sessions_road  # noqa: E402
DATE_RE = re.compile(r"(\d{4}-\d\d-\d\d)")
KIND_EMOJI = {"live": "🚀", "mission": "🏁", "ruling": "⚖️", "rule": "📏", "incident": "⚠️", "milestone": "🧭"}
DEFAULT_CONFIG = {
    "version": 1,
    "progress": {"label": "steps done", "source": "manual", "done": None, "total": None},
    "releases": {"source": "auto"},
    "waiting": {"source": "auto"},
    "staleDays": 5,
    "start": None,
}
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|sk_(live|test)_[A-Za-z0-9]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|xox[abposr]-|"
    r"-----BEGIN|eyJ[A-Za-z0-9_-]{15,}\.|\b(password|passwd|pwd|token|secret|api[_-]?key)\b\s*[:=]\s*\S+|[A-Za-z0-9+/_=-]{40,})",
    re.I,
)
# Lines that are not the owner typing: relayed messages from other sessions, agents, scheduled tasks, notifications,
# command wrappers, skill loads, compaction summaries. The same list is used by the Master's sweep (sweep.mjs).
AUTOMATED_RE = re.compile(
    r"^\s*(<(cross-session-message|task-notification|agent-message|scheduled-task|command-name|command-message|command-args|"
    r"local-command|bash-|user-memory|system-reminder|tool_result|function_results|side-sessions-event)|Caveat:|\[Request interrupted|"
    r"This session is being continued|Base directory for this skill|\[Image)|This came from another Claude session",
    re.I,
)


# ---------------------------------------------------------------- helpers
def now():
    return dt.datetime.now(dt.timezone.utc)


def run_git(root, *args):
    try:
        r = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def is_git(root):
    return (run_git(root, "rev-parse", "--is-inside-work-tree") or "").strip() == "true"


def short_label(text, limit=48):
    t = re.sub(r"\s+", " ", str(text)).strip().rstrip(".")
    if len(t) <= limit:
        return t
    cut = t[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:-·")
    return (cut or t[: limit - 1]) + "…"


def read_json(p, fallback):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return fallback


def write_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def ev(date, kind, what, source, label=None, quote=None):
    e = {"date": date, "kind": kind, "what": re.sub(r"\s+", " ", what).strip().replace(" · ", " - "), "source": source, "label": short_label(label or what)}
    if quote:
        e["quote"] = quote
    return e


# ---------------------------------------------------------------- where things live
def transcript_dir(project, home=None):
    """This project's Claude Code transcript folder: <config>/projects/<project path, every non-alphanumeric char -> '-'>."""
    base = Path(os.environ["CLAUDE_CONFIG_DIR"]) if os.environ.get("CLAUDE_CONFIG_DIR") else Path(home or os.environ.get("TRACK_HOME") or Path.home()) / ".claude"
    p = str(project) if re.match(r"^[A-Za-z]:[\\/]", str(project)) or str(project).startswith("/") else str(Path(project).resolve())
    return base / "projects" / re.sub(r"[^A-Za-z0-9]", "-", p)


def transcript_dirs(project, home=None):
    """Every transcript folder of this project. Claude Code shortens very long folder names (keeps the start, adds a
    hash), and sessions started in a subfolder get their own folder: both are found here. A folder found by prefix only
    counts when its transcripts say they ran in this project (their « cwd »), so a sibling project is never read."""
    exact = transcript_dir(project, home)
    base, enc = exact.parent, exact.name
    proj = str(project) if re.match(r"^[A-Za-z]:[\\/]", str(project)) or str(project).startswith("/") else str(Path(project).resolve())
    out = [exact] if exact.is_dir() else []
    if not base.is_dir():
        return out
    for d in sorted(base.iterdir()):
        if not d.is_dir() or d == exact:
            continue
        long_cut = len(enc) > 200 and d.name.startswith(enc[:200])
        sub = d.name.startswith(enc + "-")
        if not (long_cut or sub):
            continue
        cwd = _first_cwd(d)
        if cwd is None:
            if long_cut:
                out.append(d)
            continue
        if _inside(cwd, proj):
            out.append(d)
    return out


def _first_cwd(folder):
    for f in sorted(folder.glob("*.jsonl"))[:3]:
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh):
                    if i > 50:
                        break
                    try:
                        cwd = json.loads(line).get("cwd")
                    except Exception:
                        continue
                    if cwd:
                        return cwd
        except Exception:
            continue
    return None


def _inside(child, parent):
    norm = lambda p: os.path.normcase(os.path.normpath(str(p).replace("\\", "/"))).rstrip("\\/")
    c, p = norm(child), norm(parent)
    return c == p or c.startswith(p + os.sep) or c.startswith(p + "/")


def find_control(root):
    root = Path(root)
    cfg = read_json(root / "tekflow.config.json", {})
    cfg = cfg if isinstance(cfg, dict) else {}
    if cfg.get("controlDir") and (root / cfg["controlDir"]).is_dir():
        return root / cfg["controlDir"]
    if (root / "_tekflow").is_dir():
        return root / "_tekflow"
    return None


def track_dir(root):
    """<control>/track, unless tekflow.config.json names « trackDir » (Tekflow installed after [track]: the data stays where it was)."""
    cfg = read_json(Path(root) / "tekflow.config.json", {})
    if isinstance(cfg, dict) and cfg.get("trackDir") and not Path(cfg["trackDir"]).is_absolute() and ".." not in Path(cfg["trackDir"]).parts:
        return Path(root) / cfg["trackDir"]
    c = find_control(root)
    return (c or Path(root) / "_tekflow") / "track"


# ---------------------------------------------------------------- the owner's words (private)
def _texts(content):
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
            return []
        return [p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"]
    return []


def extract_quotes(paths, skip_ids=()):
    """Owner lines only, verbatim. Skips meta, sidechains, tool results, system blocks, commands and anything secret-looking."""
    out = []
    for f in paths:
        f = Path(f)
        if f.stem in skip_ids:
            continue
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except Exception:
            continue
        with fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if not isinstance(o, dict) or o.get("type") != "user" or o.get("isMeta") or o.get("isSidechain") or o.get("isCompactSummary") or o.get("toolUseResult") is not None:
                    continue
                for t in _texts((o.get("message") or {}).get("content")):
                    t = re.sub(r"<system-reminder>[\s\S]*?</system-reminder>", "", t or "").strip()
                    if not t or len(t) > 2000 or AUTOMATED_RE.search(t) or SECRET_RE.search(t):
                        continue
                    if sessions_road.role(o, t) != "owner":  # passed on by another session or the app
                        continue
                    out.append({"date": str(o.get("timestamp", ""))[:10], "at": str(o.get("timestamp", ""))[:19], "text": t, "session": f.stem})
    return sorted([q for q in out if DATE_RE.match(q["date"])], key=lambda q: q["at"])


def private_ids(control):
    s = read_json(Path(control) / "sessions.json", {}) if control else {}
    ids = set(s.get("privateSessions", []))
    for x in s.get("sessions", []):
        if x.get("key") in ids or x.get("ccdId") in ids:
            ids.add(x.get("transcript"))
    return ids


# ---------------------------------------------------------------- git
def git_backfill(root):
    root = Path(root)
    if not is_git(root):
        return []
    evs = []
    first = (run_git(root, "log", "--reverse", "--date=short", "--format=%ad|%s", "--max-parents=0", "--all") or "").splitlines()
    if first:
        d, _, s = first[0].partition("|")
        evs.append(ev(d, "milestone", f"Project started: first commit ({s})", "git", "Project started"))
    for line in (run_git(root, "for-each-ref", "--sort=creatordate", "--format=%(creatordate:short)|%(refname:short)", "refs/tags") or "").splitlines():
        d, _, tag = line.partition("|")
        if DATE_RE.match(d):
            evs.append(ev(d, "live", f"Release {tag} tagged", "git tag", f"Release {tag}"))
    for line in (run_git(root, "log", "--all", "--merges", "--date=short", "--format=%ad|%s", "-n", "200") or "").splitlines():
        d, _, s = line.partition("|")
        m = re.search(r"Merge (?:branch|pull request) '?([^' ]+)'?", s)
        name = m.group(1) if m else s
        evs.append(ev(d, "milestone", f"Merged {name}: {s}", "git merge", f"Merged {name}"))
    for ref in (run_git(root, "for-each-ref", "--format=%(refname)", "refs/remotes") or "").splitlines():
        if ref.endswith("/HEAD"):
            continue
        seen = set()
        for line in (run_git(root, "log", "-g", "--date=short", "--format=%gd\t%gs", ref) or "").splitlines():
            sel, _, msg = line.partition("\t")
            m = DATE_RE.search(sel)
            if m and "update by push" in msg and m.group(1) not in seen:
                seen.add(m.group(1))
                short = ref.replace("refs/remotes/", "")
                evs.append(ev(m.group(1), "milestone", f"Pushed {short}", "git reflog", f"Pushed {short}"))
    return evs


# ---------------------------------------------------------------- Tekflow control files
def _table_rows(text):
    rows = []
    for line in text.splitlines():
        if line.startswith("|") and not re.match(r"^\|\s*-", line):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def ledger_rows(control):
    p = Path(control) / "LEDGER.md" if control else None
    if not p or not p.exists():
        return []
    out = []
    for cells in _table_rows(p.read_text(encoding="utf-8", errors="replace")):
        if len(cells) >= 3 and cells[0].isdigit() and DATE_RE.fullmatch(cells[1]):
            out.append({"n": int(cells[0]), "date": cells[1], "what": cells[2]})
    return out


def control_events(control):
    if not control or not Path(control).is_dir():
        return []
    control = Path(control)
    evs = [ev(r["date"], "live", f"Release {r['n']}: {r['what']}", "LEDGER.md", f"Release {r['n']}: {r['what']}") for r in ledger_rows(control)]
    for f in sorted((control / "rulings").glob("*.md")) if (control / "rulings").is_dir() else []:
        m = DATE_RE.fullmatch(f.stem)
        if not m:
            continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            r = re.match(r"^- ([^:]+):\s*«\s*(.+?)\s*»\s*(?:→\s*(.*))?$", line)
            if r and not r.group(1).startswith("<"):
                evs.append(ev(f.stem, "ruling", f"{r.group(1)}: {r.group(3) or r.group(2)}", f"rulings/{f.name}", r.group(1), quote=r.group(2)))
    rul = control / "brain" / "technique" / "RULINGS.md"
    if rul.exists():
        for m in re.finditer(r"^## (R-\d+) (.+?) \((\d{4}-\d\d-\d\d)", rul.read_text(encoding="utf-8", errors="replace"), re.M):
            evs.append(ev(m.group(3), "rule", f"Technical ruling {m.group(1)}: {m.group(2)}", "brain/technique/RULINGS.md", f"{m.group(1)}: {m.group(2)}"))
    kinds = {"plans": "Plan", "reports": "Report", "briefs": "Brief", "handoffs": "Handoff"}
    for sub, word in kinds.items():
        d = control / sub
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*.md")):
            m = DATE_RE.search(f.name)
            if m:
                topic = re.sub(r"[-_]+", " ", f.stem.replace(m.group(1), "")).strip() or f.stem
                evs.append(ev(m.group(1), "milestone", f"{word}: {topic}", f"{sub}/{f.relative_to(d).as_posix()}", f"{word}: {topic}"))
    return evs


def changelog_events(root):
    p = Path(root) / "CHANGELOG.md"
    if not p.exists():
        return []
    evs = []
    for m in re.finditer(r"^##\s+\[?([^\]\s]+)\]?\s*(?:-|–|\()?\s*(\d{4}-\d\d-\d\d)", p.read_text(encoding="utf-8", errors="replace"), re.M):
        evs.append(ev(m.group(2), "live", f"Version {m.group(1)} in the changelog", "CHANGELOG.md", f"Version {m.group(1)}"))
    return evs


def queue_from_control(control):
    """Open owner questions: rows with an empty Answer in owner-questions.md and owner-questions/<date>.md."""
    if not control:
        return []
    control = Path(control)
    files = [control / "owner-questions.md"] + (sorted((control / "owner-questions").glob("*.md")) if (control / "owner-questions").is_dir() else [])
    out = []
    for f in files:
        if not f.exists():
            continue
        fdate = DATE_RE.fullmatch(f.stem).group(1) if DATE_RE.fullmatch(f.stem) else dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%d")
        rows = _table_rows(f.read_text(encoding="utf-8", errors="replace"))
        if not rows:
            continue
        head = [h.lower() for h in rows[0]]
        col = lambda name: next((i for i, h in enumerate(head) if h.startswith(name)), None)
        iq, io, iw, iwho, ia, ians, iid = col("named question"), col("options"), col("why it matters"), col("who waits"), col("asked"), col("answer"), col("id")
        if iq is None or ians is None:
            continue
        for cells in rows[1:]:
            cells += [""] * (len(head) - len(cells))
            if cells[ians] or not cells[iq] or cells[iq].startswith("<"):
                continue
            asked = DATE_RE.search(cells[ia]).group(1) if ia is not None and DATE_RE.search(cells[ia]) else fdate
            out.append({
                "id": (cells[iid] if iid is not None else "") or short_label(cells[iq], 30),
                "title": cells[iq], "short": short_label(cells[iq], 60),
                "what": (cells[iw] if iw is not None else "") or (cells[io] if io is not None else "") or cells[iq],
                "askedOn": asked, "askedOnSource": f.name,
                "after": f"{cells[iwho]} can go on." if iwho is not None and cells[iwho] else "The work it blocks can go on.",
                "group": "choice" if io is not None and cells[io] else "quick",
            })
    return out


# ---------------------------------------------------------------- statistics
def progress(root, control, cfg):
    p = dict(DEFAULT_CONFIG["progress"], **(cfg.get("progress") or {}))
    src, done, total = p.get("source", "manual"), None, p.get("total")
    if src == "manual":
        done = p.get("done")
    elif src == "ledger-rows":
        done = len(ledger_rows(control))
    elif src == "git-tags":
        done = len([t for t in (run_git(root, "tag") or "").splitlines() if t.strip()]) if is_git(root) else None
    elif src.startswith("checklist:"):
        f = Path(root) / src.split(":", 1)[1]
        if f.exists():
            t = f.read_text(encoding="utf-8", errors="replace")
            done, total = len(re.findall(r"^\s*[-*] \[[xX]\]", t, re.M)), len(re.findall(r"^\s*[-*] \[[ xX]\]", t, re.M))
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    return {"label": p.get("label") or "steps done", "value": num(done), "total": num(total), "source": src}


def releases(root, control, cfg):
    src = (cfg.get("releases") or {}).get("source", "auto")
    dates = []
    if src in ("auto", "ledger"):
        dates = [r["date"] for r in ledger_rows(control)]
    if (src == "git-tags" or (src == "auto" and not dates)) and is_git(root):
        dates = [l for l in (run_git(root, "for-each-ref", "--sort=creatordate", "--format=%(creatordate:short)", "refs/tags") or "").splitlines() if DATE_RE.match(l)]
    if src.startswith("file:"):
        f = Path(root) / src.split(":", 1)[1]
        dates = sorted(DATE_RE.findall(f.read_text(encoding="utf-8", errors="replace"))) if f.exists() else []
    last = max(dates) if dates else None
    return {"count": len(dates), "last": last, "daysSince": (now().date() - dt.date.fromisoformat(last)).days if last else None, "source": src}


def gitstats(root):
    if not is_git(root):
        return {"unpushedCommits": None, "unpushedBranches": {}, "hasRemote": False}
    has_remote = bool((run_git(root, "remote") or "").strip())
    branches = {}
    for b in (run_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").splitlines():
        n = (run_git(root, "rev-list", "--count", b, "--not", "--remotes") or "").strip()
        if n.isdigit() and int(n):
            branches[b] = int(n)
    total = (run_git(root, "rev-list", "--count", "--branches", "--not", "--remotes") or "").strip()
    return {"unpushedCommits": int(total) if total.isdigit() else None, "unpushedBranches": branches, "hasRemote": has_remote}


def parse_usage(raw):
    if raw is None:
        return []
    u = json.loads(raw) if isinstance(raw, str) else raw
    if isinstance(u, dict):
        names = {"h5": "of this 5-hour window", "weekAll": "of the week", "week": "of the week"}
        u = [{"label": names.get(k, k), "value": v} for k, v in u.items()]
    return [{"label": str(x.get("label", "")), "value": x.get("value") if isinstance(x.get("value"), (int, float)) else None} for x in u if isinstance(x, dict)]


# ---------------------------------------------------------------- timeline file
TIMELINE_HEAD = """# Timeline (append-only: never edit or remove a line, only add)

Format: date · kind · what · source. Kinds: 🚀 live · 🏁 mission · ⚖️ ruling · 📏 rule · ⚠️ incident · 🧭 milestone.
Every line needs a short label in narrative.json « timelineShort » (key « date|start of the text »); [track] writes it for the lines it adds.
"""


def timeline_keys(path):
    keys = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = [p.strip() for p in line[2:].split(" · ")] if line.startswith("- 20") else []
            if len(parts) >= 3:
                keys.add(f"{parts[0]}|{parts[2]}")
    return keys


def append_events(td, events, narrative):
    """Append events not already in TIMELINE.md (by date|what), in date order, and record their labels.
    Quotes found in the owner's rulings are NOT put in narrative.json (which feeds the page): they go to
    private/quote-candidates.json, and only the Master copies one into « timelineQuotes » on purpose."""
    path = td / "TIMELINE.md"
    have = timeline_keys(path)
    new = []
    for e in sorted(events, key=lambda e: e["date"]):
        k = f"{e['date']}|{e['what']}"
        if k in have:
            continue
        have.add(k)
        new.append(e)
        narrative.setdefault("timelineShort", {})[k] = e["label"]
    if new:
        text = path.read_text(encoding="utf-8") if path.exists() else TIMELINE_HEAD
        if not text.endswith("\n"):
            text += "\n"
        text += "".join(f"- {e['date']} · {KIND_EMOJI[e['kind']]} · {e['what']} · {e['source']}\n" for e in new)
        path.write_text(text, encoding="utf-8")
    cands = [{"key": f"{e['date']}|{e['what']}", "quote": e["quote"], "source": e["source"]} for e in new if e.get("quote")]
    if cands:
        cp = td / "private" / "quote-candidates.json"
        old = read_json(cp, [])
        old = old if isinstance(old, list) else []
        have_q = {(c.get("key"), c.get("quote")) for c in old if isinstance(c, dict)}
        write_json(cp, old + [c for c in cands if (c["key"], c["quote"]) not in have_q])
    return new


# ---------------------------------------------------------------- commands
def _gitignore(root, td):
    priv = td / "private"
    priv.mkdir(parents=True, exist_ok=True)
    (priv / ".gitignore").write_text("*\n", encoding="utf-8")
    if not is_git(root):
        return False
    rel = td.relative_to(root).as_posix()
    lines = [f"{rel}/private/", f"{rel}/page/data.json", f"{rel}/page/track.html", f"{rel}/narrative.json"]
    gi = Path(root) / ".gitignore"
    old = gi.read_text(encoding="utf-8") if gi.exists() else ""
    missing = [l for l in lines if l not in old.splitlines()]
    if missing:
        head = "# [track] private data and built pages (snapshots, quotes, usage, figures, the Master's words)\n"
        gi.write_text(old + ("" if not old or old.endswith("\n") else "\n") + head + "".join(l + "\n" for l in missing), encoding="utf-8")
    return True


def _copy_page(td):
    src, dst = HERE / "page" / "index.html", td / "page" / "index.html"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copyfile(src, dst)
    elif dst.read_bytes() != src.read_bytes():
        shutil.copyfile(src, dst.with_name("index.html.tekflow-new"))


def init(root, answers=None):
    root = Path(root).resolve()
    control = find_control(root)
    td = track_dir(root)
    for sub in ["page", "private/snapshots"]:
        (td / sub).mkdir(parents=True, exist_ok=True)
    ignored = _gitignore(root, td)
    cfg_path = td / "track.config.json"
    if not cfg_path.exists():
        cfg = json.loads(json.dumps(DEFAULT_CONFIG))
        for k, v in (answers or {}).items():
            cfg[k] = dict(cfg.get(k) or {}, **v) if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
        write_json(cfg_path, cfg)
    narr_path = td / "narrative.json"
    if not narr_path.exists():
        write_json(narr_path, read_json(HERE / "narrative.example.json", {}))
    _copy_page(td)
    # [track] keeps its own settings in track.config.json; it never writes tekflow.config.json (that file means
    # « the Tekflow system is installed », and only the scaffolder writes it).
    # backfill, once: git, control files, changelog, transcripts
    tdir = transcript_dir(root)
    tdirs = transcript_dirs(root)
    files = sorted(f for d in tdirs for f in d.glob("*.jsonl"))
    quotes = extract_quotes(files, skip_ids=private_ids(control))
    write_json(td / "private" / "quotes.json", quotes)
    events = git_backfill(root) + control_events(control) + changelog_events(root)
    if quotes:
        events.append(ev(quotes[0]["date"], "milestone", "First Claude session in this project", "transcripts", "First Claude session"))
    events.append(ev(now().strftime("%Y-%m-%d"), "milestone", "[track] started: this page and its timeline", "track", "[track] started"))
    narrative = read_json(narr_path, {})
    added = append_events(td, events, narrative)
    if not (td / "TIMELINE.md").exists():
        (td / "TIMELINE.md").write_text(TIMELINE_HEAD, encoding="utf-8")
    write_json(narr_path, narrative)
    out = refresh(root, quiet=True)
    out.update({"trackDir": str(td), "backfilled": len(added), "quotes": len(quotes), "transcriptDir": str(tdir), "transcriptDirs": [str(d) for d in tdirs], "transcripts": len(files), "gitignoreUpdated": ignored})
    if not tdirs:
        out["transcriptNote"] = f"no transcript folder found for this project (looked for {tdir.name} under {tdir.parent}); the timeline uses git and files only"
    return out


def refresh(root, usage=None, quiet=False):
    root = Path(root).resolve()
    control = find_control(root)
    td = track_dir(root)
    if not (td / "track.config.json").exists():
        raise SystemExit("[track] has no config here yet: run `track.py init` first (first use).")
    cfg = dict(DEFAULT_CONFIG, **read_json(td / "track.config.json", {}))
    snaps = sorted((td / "private" / "snapshots").glob("*.json"))
    prev = read_json(snaps[-1], None) if snaps else None
    stale = {}
    for f in [control / "owner-questions.md"] if control else []:
        if f.exists():
            age = round((now().timestamp() - f.stat().st_mtime) / 86400, 1)
            if age > cfg.get("staleDays", 5):
                stale[f.name] = age
    waiting_src = (cfg.get("waiting") or {}).get("source", "auto")
    queue = queue_from_control(control) if waiting_src in ("auto", "control") else []
    stats = {
        "at": now().isoformat(timespec="seconds"),
        "progress": progress(root, control, cfg),
        "releases": releases(root, control, cfg),
        "git": gitstats(root),
        "queue": queue,
        "usage": parse_usage(usage),
        "stale": stale,
    }
    stamp = now().strftime("%Y%m%dT%H%M%S%fZ")
    write_json(td / "private" / "snapshots" / f"{stamp}.json", stats)
    # new timeline lines since the last run (append-only, deduplicated)
    narrative = read_json(td / "narrative.json", {})
    added = append_events(td, git_backfill(root) + control_events(control) + changelog_events(root), narrative)
    write_json(td / "narrative.json", narrative)
    # per-session roads, from local transcripts only, when the Master has written the session list
    roads = None
    slist = td / "private" / "sessions-list.json"
    if slist.exists():
        roads = sessions_road.update(slist, td / "private", transcript_dirs=transcript_dirs(root), extra_private=private_ids(control) - {None},
                                     labels=narrative.get("sessionLabels") or {})
    import build_data
    data, missing = build_data.build(td)
    out = {"trackDir": str(td), "snapshot": stamp, "previous": (prev or {}).get("at"), "newTimelineLines": len(added), "waiting": len(data["queue"]),
           "events": len(data["timeline"]["events"]), "missingLabels": missing, "page": str(td / "page" / "track.html"),
           "sessions": len(data.get("sessions") or []), "unmatchedTranscripts": len((roads or {}).get("unmatched") or []),
           "sessionsNote": None if roads is not None else "no private/sessions-list.json yet: write it from the app's session list to see each session's road"}
    if not quiet:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] not in ("init", "refresh"):
        print(__doc__)
        return 1
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None

    def json_opt(name):
        f, raw = opt(f"--{name}-file"), opt(f"--{name}")
        if f:
            return json.loads(Path(f).read_text(encoding="utf-8-sig"))
        return json.loads(raw) if raw else None

    root = Path(opt("--project") or ".")
    if argv[0] == "init":
        out = init(root, json_opt("answers"))
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        out = refresh(root, usage=json_opt("usage"))
    return 1 if out.get("missingLabels") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
