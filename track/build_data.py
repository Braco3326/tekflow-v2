"""[track]: build page/data.json and the self-contained page/track.html for one project's track folder.

Usage:  python3 build_data.py <track folder>     (Windows: py -3)     (track.py refresh calls it for you)
Reads private/snapshots (latest + previous for arrows), narrative.json, TIMELINE.md, track.config.json.
page/index.html holds no data and fetches ./data.json (for an artifact or a local server);
page/track.html is the same page with the data written inside, so it opens straight from disk.
Exit code 1 (and a list) when a TIMELINE.md line has no short label in narrative.json « timelineShort ».
Private data (quotes file, usage history) never goes into data.json except quotes the Master copied into narrative.json.
Per-session roads come from private/sessions.json (sessions_road.py); only what the page shows goes into data.json.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sessions_road  # noqa: E402

GROUP_KEYS = ["quick", "choice", "only-you", "sessions"]
GROUP_LABELS = {"quick": "A quick yes", "choice": "A choice to make", "only-you": "Only you can do these", "sessions": "Sessions asking you"}
KIND_WORDS = {"live": "went live", "ruling": "you decided", "rule": "house rule", "incident": "went wrong", "milestone": "a step forward", "mission": "finished"}
KIND = {"🚀": "live", "🏁": "mission", "⚖️": "ruling", "⚖": "ruling", "📏": "rule", "⚠️": "incident", "⚠": "incident", "🧭": "milestone"}


def rd(p, fallback=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return fallback


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def keyed(mapping, e):
    for key, val in (mapping or {}).items():
        d, _, prefix = key.partition("|")
        if d == e["date"] and e["what"].startswith(prefix):
            return val
    return None


def parse_timeline(path, n, words):
    events = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("- 20"):
            continue
        parts = [p.strip() for p in line[2:].split(" · ")]
        if len(parts) < 3 or not re.match(r"^\d{4}-\d\d-\d\d$", parts[0]):
            continue
        kind = KIND.get(parts[1]) or KIND.get(parts[1].replace("️", ""))
        if not kind:
            continue
        e = {"date": parts[0], "kind": kind, "what": parts[2], "source": parts[3] if len(parts) > 3 else "", "word": words[kind]}
        q = keyed(n.get("timelineQuotes"), e)
        if isinstance(q, dict) and str(q.get("quote", "")).strip():
            e["quote"], e["quoteSource"] = q["quote"], q.get("source", "")
        label, plain = keyed(n.get("timelineShort"), e), keyed(n.get("timelinePlain"), e)
        if isinstance(label, str) and label.strip():
            e["label"] = label.strip()
        if isinstance(plain, str) and plain.strip():
            e["plain"] = plain.strip()
        if keyed({k: True for k in n.get("timelineBig", [])}, e):
            e["big"] = True
        events.append(e)
    events.sort(key=lambda e: e["date"])
    return events


def days_between(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def build(td):
    td = Path(td)
    snaps = sorted((td / "private" / "snapshots").glob("*.json"))
    if not snaps:
        raise SystemExit("no snapshot yet: run track.py refresh first")
    s = rd(snaps[-1], {})
    prev = rd(snaps[-2], {}) if len(snaps) > 1 else {}
    n = rd(td / "narrative.json", {})
    cfg = rd(td / "track.config.json", {})
    today = s["at"][:10]

    # per-session roads: private/sessions.json is written by sessions_road.update() at refresh (track.py)
    sessions, sessions_info, session_asks = sessions_road.page_data(rd(td / "private" / "sessions.json", {}), td / "private" / "sessions-list.json")
    by_id = {}
    for q in (s.get("queue") or []) + session_asks + (n.get("queue") or []):  # the Master's lines win over the automatic ones with the same id
        by_id[q.get("id") or q.get("title")] = dict(q)
    queue = sorted([q for q in by_id.values() if q.get("title") and re.match(r"^\d{4}-\d\d-\d\d$", str(q.get("askedOn", "")))], key=lambda q: q["askedOn"])
    for q in queue:
        q["group"] = q.get("group") if q.get("group") in GROUP_KEYS else "quick"
        q["short"] = str(q.get("short") or q["title"]).strip()[:60]
        q.setdefault("what", q["title"])
        q.setdefault("after", "The work it blocks can go on.")
        if q.get("askedOnApprox") is not True:
            q.pop("askedOnApprox", None)
        q["daysWaiting"] = max(0, days_between(q["askedOn"], today))
        if not str(q.get("quote", "")).strip():
            q.pop("quote", None)
            q.pop("quoteSource", None)
    almost = [a for a in n.get("almost", []) if a.get("title")]
    for a in almost:
        if not str(a.get("quote", "")).strip():
            a.pop("quote", None)

    p, pp = s.get("progress") or {}, prev.get("progress") or {}
    rel, prel = s.get("releases") or {}, prev.get("releases") or {}
    top = {
        "progress": {"value": num(p.get("value")), "prev": num(pp.get("value")), "total": num(p.get("total")), "label": p.get("label") or "steps done", "ticked": num(n.get("progressTicked"))},
        "waiting": {"value": len(queue), "prev": num(prev.get("waiting"))},
        "daysSinceRelease": {"value": num(rel.get("daysSince")), "prev": num(prel.get("daysSince"))},
    }
    branches = (s.get("git") or {}).get("unpushedBranches") or {}
    local = {
        "commits": num((s.get("git") or {}).get("unpushedCommits")),
        "branches": len(branches),
        "hasRemote": bool((s.get("git") or {}).get("hasRemote")),
        "list": [{"name": k, "commits": v} for k, v in sorted(branches.items(), key=lambda x: -x[1])],
    }
    src_words = {"manual": "the numbers in track.config.json", "ledger-rows": "rows of LEDGER.md", "git-tags": "git tags"}
    psrc = p.get("source", "manual")
    sources = [
        {"figure": f"Progress ({top['progress']['label']})", "from": src_words.get(psrc, psrc.replace("checklist:", "ticked boxes in "))},
        {"figure": "Waiting for your word", "from": "open rows of owner-questions (Tekflow) and the lines the Master writes in narrative.json; each carries the file its date comes from"},
        {"figure": "Days since last release", "from": {"auto": "LEDGER.md rows, else git tags", "ledger": "LEDGER.md rows", "git-tags": "git tags"}.get(rel.get("source", "auto"), str(rel.get("source")))},
        {"figure": "Plan usage", "from": "the app's usage meter, read by the Master at [track] time (stored privately)"},
        {"figure": "Local work", "from": "git: commits on no remote branch"},
        {"figure": "Timeline", "from": "TIMELINE.md (append-only): git history, Tekflow control files, the changelog; your words copied from this project's chats"},
        {"figure": "Sessions", "from": "this project's chat files on this computer (each session's plans and wrap-ups), matched to the session list the Master writes in private/sessions-list.json; no session is woken; private sessions are never read"},
    ]
    words = {**KIND_WORDS, **{k: v for k, v in (n.get("kindWords") or {}).items() if k in KIND_WORDS and str(v).strip()}}
    labels = {**GROUP_LABELS, **(n.get("groupLabels") or {})}
    events = parse_timeline(td / "TIMELINE.md", n, words)
    missing = [f"{e['date']} | {e['what'][:60]}" for e in events if "label" not in e]
    start = cfg.get("start") or (events[0]["date"] if events else today)
    data = {
        "schema": 3,
        "updatedAt": s["at"],
        "builtAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "previousAt": prev.get("at"),
        "snapshot": snaps[-1].name,
        "today": today,
        "title": n.get("title") or "Track",
        "headline": n.get("headline", ""),
        "changed": n.get("changed", []),
        "top": top,
        "queue": queue,
        "almost": almost,
        "usage": s.get("usage") or [],
        "timeline": {"start": start, "end": today, "events": events},
        "groups": [{"key": k, "label": labels[k]} for k in GROUP_KEYS],
        "kindWords": words,
        "live": n.get("live", []),
        "leftovers": n.get("leftovers", []),
        "local": local,
        "stale": s.get("stale") or {},
        "sources": sources,
        "sessions": sessions,
        "sessionsInfo": sessions_info,
    }
    if s.get("waiting") != len(queue):  # remember the queue size for the next arrow
        s["waiting"] = len(queue)
        snaps[-1].write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    page = td / "page"
    page.mkdir(exist_ok=True)
    (page / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    write_standalone(page, data)
    return data, missing


def write_standalone(page, data):
    html = (page / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'\s*<link rel="preconnect"[^>]*>', "", html)
    html = re.sub(r'\s*<link href="https://fonts\.googleapis\.com[^>]*>', "", html)
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("<script>", f"<script>window.TRACK_DATA={blob};</script>\n<script>", 1)
    (page / "track.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    d, miss = build(sys.argv[1])
    print("ok", len(d["timeline"]["events"]), "events,", len(d["queue"]), "waiting")
    for m in miss:
        print("no short label:", m.encode("ascii", "replace").decode())
    sys.exit(1 if miss else 0)
