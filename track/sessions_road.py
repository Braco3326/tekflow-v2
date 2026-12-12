"""[track] per-session roads: where each work session stopped, read from local chat transcripts only.

Usage (build_data.py and track.py refresh call it for you):
  python3 sessions_road.py <sessions-list.json> <private folder> [--projects <transcripts root>]

sessions-list.json (written by the Master from the app's session list at each [track]):
  {"private": [ids never read], "privateFolders": [folder names never read],
   "sessions": [{"id", "title", "cwd", "lastActivityAt" (ISO time or "live"), "state", "cli" (optional transcript id)}]}

What it does
- Finds the transcripts of the sessions' working folders (<config>/projects/<cwd, every non-alphanumeric char -> '-'>,
  top-level *.jsonl only: no subagent logs). Wakes no session, sends nothing.
- Private first: a transcript named after a private session is never opened; any other transcript is opened only to
  read its working folder from the first lines, and is closed at once if that folder is private.
- Incremental: <private>/sessions-index.json keeps, per transcript, the byte offset, size, mtime, a fingerprint of the
  first bytes and the parse state; only appended complete lines are parsed. A shorter or rewritten file is parsed again.
- Mission = one request: starts at an update_plan with items and scope first_task / new_task, or at the first plan
  after a new message from the owner, whatever its scope; the owner's answer to the session's own question, messages
  passed on by other sessions and continuation plans extend it. Task = plan item
  with its last known status (completed, in_progress, pending; « dropped » when a later plan replaced it unfinished).
- Maps each transcript to an app session: the given « cli » id, else title evidence (custom-title lines) and the time of
  the last line against lastActivityAt, else the time alone. Same-title transcripts that end just before the matched
  one starts are its earlier parts. Everything else is listed as unmatched, never guessed.
- Writes <private>/sessions.json (private). Never prints transcript text. Lines that look like secrets are dropped,
  and relayed or automated lines are never taken as the owner's words.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

VERSION = 1
PAUSE_DAYS = 7
TITLE_MAX = 140
TEXT_MAX = 160
LABEL_WORDS = 8
HEAD_BYTES = 4096
CHAIN_GAP_S = 15 * 60
TIME_MATCH_S = 5
KEEP_STOPS = 12

# Same patterns as track.py (a test checks they stay equal).
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|sk_(live|test)_[A-Za-z0-9]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|xox[abposr]-|"
    r"-----BEGIN|eyJ[A-Za-z0-9_-]{15,}\.|\b(password|passwd|pwd|token|secret|api[_-]?key)\b\s*[:=]\s*\S+|[A-Za-z0-9+/_=-]{40,})",
    re.I,
)
AUTOMATED_RE = re.compile(
    r"^\s*(<(cross-session-message|task-notification|agent-message|scheduled-task|command-name|command-message|command-args|"
    r"local-command|bash-|user-memory|system-reminder|tool_result|function_results|side-sessions-event)|Caveat:|\[Request interrupted|"
    r"This session is being continued|Base directory for this skill|\[Image)|This came from another Claude session",
    re.I,
)
RELAY_ORIGINS = {"peer", "host_synthetic", "sdk"}
TS_RE = re.compile(rb'"timestamp":\s*"(\d{4}-\d\d-\d\dT[0-9:.]+Z?)"')
WANTED = (b'"user"', b"update_plan", b"wrap_up", b"custom-title", b"set_session_title")


# ---------------------------------------------------------------- small helpers
def parse_ts(s):
    if not s or not isinstance(s, str):
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def clean(text):
    t = re.sub(r"<system-reminder>[\s\S]*?</system-reminder>", "", text or "")
    t = re.sub(r"</?pasted_content[^>]*>", "", t)
    return t.strip()


def trim(text, limit):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(t) <= limit:
        return t
    cut = t[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:-·")
    return (cut or t[: limit - 1]) + "…"


def safe(text, limit=TEXT_MAX):
    """Trimmed text, or None when it is empty or looks like a secret."""
    t = trim(text, limit)
    return None if not t or SECRET_RE.search(t) else t


def first_sentence(text):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    return safe(m.group(1) if m else t, 220)


def short_label(text):
    words = re.sub(r"\s+", " ", str(text or "")).strip().rstrip(".!?:;,").split(" ")
    out = " ".join(words[:LABEL_WORDS])
    return out + ("…" if len(words) > LABEL_WORDS else "")


def norm_title(t):
    t = re.sub(r"\(\s*this session\s*\)", " ", str(t or ""), flags=re.I)
    return " ".join(re.sub(r"[^0-9a-z]+", " ", t.lower()).split())


def _texts(content):
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
            return []
        return [p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"]
    return []


def role(o, text):
    """« owner » (typed by the owner), « relay » (a request from another session or the app), or None (automated)."""
    if not text or AUTOMATED_RE.search(text):
        return None
    origin = o.get("origin")
    origin = origin.get("kind") if isinstance(origin, dict) else origin
    turn = o.get("turnOrigin")
    turn = turn.get("kind") if isinstance(turn, dict) else turn
    if origin == "human" or turn == "human":
        return "owner"
    if (origin and "notification" in str(origin)) or (turn and "notification" in str(turn)):
        return None
    if turn in RELAY_ORIGINS or origin or o.get("promptSource"):
        return "relay"
    return "owner"  # older lines carry no origin marks


# ---------------------------------------------------------------- one transcript: the parse state
def new_state():
    return {"missions": [], "window": [], "pendingOwner": None, "pendingRelay": None, "lastOwner": None, "awaiting": False,
            "lastWrap": None, "stops": [], "title": None, "firstAt": None, "lastAt": None}


def _mission(st, at, opener):
    st["missions"].append({"n": len(st["missions"]) + 1, "startAt": at, "endAt": at, "opener": opener, "tasks": [], "lastRecap": None})
    st["window"] = []
    return st["missions"][-1]


def _set(m, i, status):
    if 0 <= i < len(m["tasks"]):
        m["tasks"][i]["s"] = status


def on_plan(st, inp, at):
    m = st["missions"][-1] if st["missions"] else None
    items = inp.get("items")
    if isinstance(items, list) and items:
        scope = inp.get("scope")
        po = st["pendingOwner"] if st["pendingOwner"] and not st["pendingOwner"].get("answer") else None
        # The owner's new message starts a mission even when the plan says « continuation » (sessions mark most plans
        # so); the owner's answer to the session's own question, and messages passed on by other sessions, continue it.
        if m is None or scope in ("first_task", "new_task") or po:
            opener = po or st["pendingRelay"]
            last = st["lastOwner"]
            lt, mt = parse_ts((last or {}).get("at")), parse_ts((m or {}).get("startAt"))
            if not opener and lt and mt and lt > mt:
                opener = last
            m = _mission(st, at, opener)
        st["pendingOwner"] = st["pendingRelay"] = None
        before = list(st["window"])
        window = []
        for it in items:
            if not isinstance(it, dict):
                continue
            text, status = safe(it.get("content"), 120), it.get("status") if it.get("status") in ("completed", "in_progress", "pending") else "pending"
            if text is None:
                text = "(a step hidden: it looked like a secret)"
            hit = next((i for i, t in enumerate(m["tasks"]) if t["t"] == text), None)
            if hit is None:
                m["tasks"].append({"t": text, "s": status})
                hit = len(m["tasks"]) - 1
            else:
                m["tasks"][hit]["s"] = status
            window.append(hit)
        for i in before:  # steps a new plan replaced before they were finished
            if i not in window and m["tasks"][i]["s"] != "completed":
                m["tasks"][i]["s"] = "dropped"
        st["window"] = window
    elif m is not None:
        w = st["window"]
        if inp.get("advance"):
            cur = next((i for i in w if m["tasks"][i]["s"] == "in_progress"), None)
            if cur is None:
                cur = next((i for i in w if m["tasks"][i]["s"] != "completed"), None)
            if cur is not None:
                _set(m, cur, "completed")
                nxt = next((i for i in w if m["tasks"][i]["s"] == "pending"), None)
                if nxt is not None:
                    _set(m, nxt, "in_progress")
        for k in inp.get("done") or []:
            if isinstance(k, int) and 1 <= k <= len(w):
                _set(m, w[k - 1], "completed")
        k = inp.get("start")
        if isinstance(k, int) and 1 <= k <= len(w) and m["tasks"][w[k - 1]]["s"] != "completed":
            _set(m, w[k - 1], "in_progress")
    if m is not None:
        m["endAt"] = at


def on_wrap(st, inp, at):
    w = {"recap": safe(inp.get("recap"), 400), "ask": safe(inp.get("ask"), 240), "blocked": bool(inp.get("blocked")), "at": at}
    st["lastWrap"] = w
    st["awaiting"] = bool(w["ask"])
    if st["missions"]:
        st["missions"][-1]["lastRecap"] = w["recap"]
        st["missions"][-1]["endAt"] = at
    _stop(st, {"at": at, "kind": "recap", "text": first_sentence(w["recap"])})


def _stop(st, s):
    if s["text"]:
        st["stops"] = (st["stops"] + [s])[-KEEP_STOPS:]


def feed(st, o):
    if not isinstance(o, dict) or o.get("isSidechain"):
        return
    at = o.get("timestamp")
    typ = o.get("type")
    if typ == "custom-title" and o.get("customTitle"):
        st["title"] = str(o["customTitle"])[:120]
        return
    if typ == "user" and not o.get("isCompactSummary") and o.get("toolUseResult") is None:
        texts = _texts((o.get("message") or {}).get("content"))
        if o.get("isMeta"):  # a message passed on by another session arrives as a meta line: a request, never the owner's words
            turn = o.get("turnOrigin")
            if (turn.get("kind") if isinstance(turn, dict) else turn) in RELAY_ORIGINS and any(clean(t) for t in texts):
                st["pendingRelay"] = {"at": at, "text": None, "by": "session"}
                st["awaiting"] = False
            return
        for raw in texts:
            text = clean(raw)
            r = role(o, text)
            if r == "owner":
                msg = {"at": at, "text": safe(text, TITLE_MAX), "answer": st["awaiting"]}
                st["pendingOwner"] = st["lastOwner"] = msg
                st["awaiting"] = False
                _stop(st, {"at": at, "kind": "you", "text": msg["text"]})
            elif r == "relay":
                st["pendingRelay"] = {"at": at, "text": None, "by": "session"}
                st["awaiting"] = False
        return
    if typ != "assistant":
        return
    for c in (o.get("message") or {}).get("content") or []:
        if not isinstance(c, dict) or c.get("type") != "tool_use" or not isinstance(c.get("input"), dict):
            continue
        name = str(c.get("name", ""))
        if name.endswith("update_plan"):
            on_plan(st, c["input"], at)
        elif name.endswith("wrap_up"):
            on_wrap(st, c["input"], at)
        elif name.endswith("set_session_title") and c["input"].get("session_id") in (None, "self") and c["input"].get("title"):
            st["title"] = str(c["input"]["title"])[:120]


# ---------------------------------------------------------------- reading files
def _first_cwd(path, max_lines=80):
    """The working folder, read from the first lines only (the file is closed right after)."""
    with open(path, "rb") as fh:
        for i, line in enumerate(fh):
            if i >= max_lines:
                break
            if b'"cwd"' not in line:
                continue
            try:
                cwd = json.loads(line).get("cwd")
            except Exception:
                continue
            if cwd:
                return str(cwd)
    return None


def _head(path, n):
    with open(path, "rb") as fh:
        return hashlib.sha1(fh.read(n)).hexdigest()


def scan(path, entry):
    """Parse what is new in one transcript. Returns (entry, lines parsed)."""
    st_ = path.stat()
    size, mtime = st_.st_size, st_.st_mtime
    ok = isinstance(entry, dict) and entry.get("v") == VERSION and isinstance(entry.get("state"), dict)
    if ok and (size < entry["offset"] or _head(path, entry["headLen"]) != entry["head"]):
        ok = False
    if ok and size == entry["size"] and mtime == entry["mtime"]:
        return entry, 0
    if not ok:
        entry = {"v": VERSION, "offset": 0, "size": 0, "mtime": 0, "head": "", "headLen": 0, "state": new_state()}
    st, parsed, offset = entry["state"], 0, entry["offset"]
    with open(path, "rb") as fh:
        fh.seek(offset)
        for line in fh:
            if not line.endswith(b"\n"):
                break  # still being written: read it next time
            offset += len(line)
            parsed += 1
            m = TS_RE.search(line)
            if m:
                ts = m.group(1).decode()
                st["firstAt"] = st["firstAt"] or ts
                if not st["lastAt"] or ts > st["lastAt"]:
                    st["lastAt"] = ts
            if not any(w in line for w in WANTED):
                continue
            if b'"tool_use_id"' in line and b"update_plan" not in line and b"wrap_up" not in line and b"set_session_title" not in line:
                continue  # a tool result: nothing for us
            try:
                feed(st, json.loads(line))
            except ValueError:
                continue
    head_len = min(HEAD_BYTES, offset)
    entry.update({"offset": offset, "size": size, "mtime": mtime, "headLen": head_len, "head": _head(path, head_len)})
    return entry, parsed


# ---------------------------------------------------------------- sessions
def projects_root():
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        return Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects"
    return Path(os.environ.get("TRACK_HOME") or Path.home()) / ".claude" / "projects"


def encode(cwd):
    return re.sub(r"[^A-Za-z0-9]", "-", str(cwd))


def _private_folder(cwd, folders):
    c = str(cwd or "").replace("\\", "/").lower()
    return any(f and str(f).replace("\\", "/").lower() in c for f in folders)


def _secs(a, b):
    return abs((a - b).total_seconds())


def map_sessions(sessions, files, now):
    """files: {stem: state}. Returns ({session id: (how, [stems oldest first])}, [unmatched stems])."""
    free = dict(files)
    out = {}

    def last(stem):
        return parse_ts(free.get(stem, files.get(stem, {})).get("lastAt"))

    def take(stem):
        free.pop(stem, None)

    # 1. given ids, 2. title evidence, 3. time alone
    for s in sessions:
        cli = s.get("cli") or s.get("transcript")
        if cli and cli in free:
            out[s["id"]] = ("given", [cli])
            take(cli)
    for s in sessions:
        if s["id"] in out:
            continue
        want = norm_title(s.get("title"))
        cands = [k for k, st in free.items() if want and norm_title(st.get("title")) == want and last(k)]
        if not cands:
            continue
        live = s.get("lastActivityAt") == "live"
        target = now if live else parse_ts(s.get("lastActivityAt"))
        if target is None:
            continue
        best = max(cands, key=last) if live else min(cands, key=lambda k: _secs(last(k), target))
        out[s["id"]] = ("title", [best])
        take(best)
    for s in sessions:
        if s["id"] in out:
            continue
        target = parse_ts(s.get("lastActivityAt"))
        if target is None:
            continue
        cands = [k for k in free if last(k) and _secs(last(k), target) <= TIME_MATCH_S]
        if len(cands) == 1:
            out[s["id"]] = ("time", cands)
            take(cands[0])
    # earlier parts: same title, ended at most CHAIN_GAP_S before the first part starts
    for sid, (how, stems) in out.items():
        while True:
            head = files[stems[0]]
            start, want = parse_ts(head.get("firstAt")), norm_title(head.get("title"))
            prev = [k for k, st in free.items() if want and norm_title(st.get("title")) == want and last(k) and start
                    and 0 <= (start - last(k)).total_seconds() <= CHAIN_GAP_S]
            if not prev:
                break
            k = max(prev, key=last)
            stems.insert(0, k)
            take(k)
    return out, sorted(free)


def summarize(s, how, states, now, labels):
    missions, stops, last_wrap, last_owner, last_at = [], [], None, None, None
    for stem in states:
        st = states[stem]
        for m in st["missions"]:
            missions.append(dict(m, id=f"{stem[:8]}-{m['n']}"))
        stops += st["stops"]
        if st["lastWrap"] and (not last_wrap or st["lastWrap"]["at"] > last_wrap["at"]):
            last_wrap = st["lastWrap"]
        if st["lastOwner"] and (not last_owner or st["lastOwner"]["at"] > last_owner["at"]):
            last_owner = st["lastOwner"]
        if st["lastAt"] and (not last_at or st["lastAt"] > last_at):
            last_at = st["lastAt"]
    if s.get("lastActivityAt") == "live":
        last_at = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    out_m = []
    for i, m in enumerate(missions):
        done = sum(1 for t in m["tasks"] if t["s"] == "completed")
        total = sum(1 for t in m["tasks"] if t["s"] != "dropped")
        state = "done" if done == total else ("open" if i == len(missions) - 1 else "set-aside")
        op = m.get("opener") or {}
        auto = short_label(first_sentence(m["lastRecap"]) if m["lastRecap"] else (m["tasks"][0]["t"] if m["tasks"] else "A request"))
        out_m.append({
            "id": m["id"], "title": op.get("text") if op and op.get("by") != "session" else None,
            "openedBy": "another session" if op.get("by") == "session" else ("you" if op else None),
            "label": str(labels.get(m["id"])).strip() if str(labels.get(m["id"]) or "").strip() else auto,
            "startAt": m["startAt"], "endAt": m["endAt"], "state": state, "done": done, "total": total,
            "recap": first_sentence(m["lastRecap"]) if m["lastRecap"] else None,
            "tasks": [{"text": t["t"], "status": t["s"]} for t in m["tasks"]],
        })
    open_m = out_m[-1] if out_m and out_m[-1]["state"] == "open" else None
    left = [t["text"] for t in open_m["tasks"] if t["status"] in ("pending", "in_progress")] if open_m else []
    step = None
    if open_m:
        step = next((t["text"] for t in open_m["tasks"] if t["status"] == "in_progress"), None) or (left[0] if left else None)
    waits = None
    if last_wrap and last_wrap.get("ask") and (not last_owner or last_owner["at"] <= last_wrap["at"]):
        waits = {"ask": last_wrap["ask"], "blocked": last_wrap["blocked"], "at": last_wrap["at"]}
    la = parse_ts(last_at)
    paused = bool(left) and la is not None and (now - la).total_seconds() > PAUSE_DAYS * 86400
    return {
        "id": s["id"], "title": s.get("title") or s["id"], "lastAt": last_at, "matchedBy": how, "transcripts": list(states),
        "missions": out_m,
        "stoppedHere": {"recap": first_sentence(last_wrap["recap"]) if last_wrap and last_wrap.get("recap") else None, "step": step,
                        "at": last_wrap["at"] if last_wrap else last_at},
        "left": left, "waitsOnYou": waits, "paused": paused, "pausedSince": last_at[:10] if paused else None,
        "older": not out_m, "stops": sorted(stops, key=lambda x: x["at"] or "")[-KEEP_STOPS:] if not out_m else [],
    }


def update(list_path, private_dir, projects_root=None, transcript_dirs=None, extra_private=(), now=None, labels=None):
    """Refresh the private index and sessions.json; return {"sessions", "unmatched", "skippedPrivate", "parsedLines"}."""
    now = now or dt.datetime.now(dt.timezone.utc)
    private_dir = Path(private_dir)
    private_dir.mkdir(parents=True, exist_ok=True)
    try:
        lst = json.loads(Path(list_path).read_text(encoding="utf-8-sig"))
    except Exception:
        lst = {}
    private = set(lst.get("private") or []) | set(extra_private or ())
    folders = list(lst.get("privateFolders") or [])
    all_sessions = [s for s in lst.get("sessions") or [] if isinstance(s, dict) and s.get("id")]
    private_files = {s.get("cli") or s.get("transcript") for s in all_sessions if s["id"] in private} | {p for p in private if p}
    sessions = [s for s in all_sessions if s["id"] not in private and not _private_folder(s.get("cwd"), folders)]
    root = Path(projects_root) if projects_root else globals()["projects_root"]()
    if transcript_dirs is None:
        cwds = sorted({s.get("cwd") for s in sessions if s.get("cwd")})
        transcript_dirs = [root / encode(c) for c in cwds]
        if not cwds and root.is_dir():
            transcript_dirs = [d for d in root.iterdir() if d.is_dir()]
    idx_path = private_dir / "sessions-index.json"
    try:
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
    except Exception:
        idx = {}
    old = idx.get("files") or {}
    files, states, skipped, parsed = {}, {}, 0, 0
    for d in transcript_dirs:
        d = Path(d)
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.jsonl")):
            stem = f.stem
            if stem in private_files:
                skipped += 1
                continue
            try:
                cwd = _first_cwd(f)
            except OSError:
                continue
            if _private_folder(cwd, folders):
                skipped += 1
                continue
            entry, n = scan(f, old.get(stem))
            parsed += n
            files[stem] = entry
            states[stem] = entry["state"]
    idx = {"v": VERSION, "updatedAt": now.isoformat(timespec="seconds"), "files": files}
    idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    mapping, unmatched = map_sessions(sessions, states, now)
    out_s = [summarize(s, mapping[s["id"]][0], {k: states[k] for k in mapping[s["id"]][1]}, now, labels or {})
             for s in sessions if s["id"] in mapping]
    out_s.sort(key=lambda x: x["lastAt"] or "", reverse=True)
    um = [{"transcript": k, "firstAt": states[k]["firstAt"], "lastAt": states[k]["lastAt"]} for k in unmatched]
    nomatch = [s["id"] for s in sessions if s["id"] not in mapping]
    out = {"builtAt": now.isoformat(timespec="seconds"), "sessions": out_s, "unmatched": um, "sessionsWithoutTranscript": nomatch,
           "skippedPrivate": skipped, "parsedLines": parsed}
    (private_dir / "sessions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def page_data(result, list_path=None):
    """What the page needs from update()'s result: (sessions, info, waiting lines for the main list).
    Transcript ids stay private; a session's question that nobody answered becomes a « sessions » waiting line."""
    result = result or {}
    sessions = []
    for s in result.get("sessions") or []:
        x = {k: v for k, v in s.items() if k != "transcripts"}
        sessions.append(x)
    read_at = None
    try:
        read_at = json.loads(Path(list_path).read_text(encoding="utf-8-sig")).get("readAt") if list_path else None
    except Exception:
        pass
    info = {"unmatched": [{"firstAt": u.get("firstAt"), "lastAt": u.get("lastAt")} for u in result.get("unmatched") or []],
            "withoutTranscript": len(result.get("sessionsWithoutTranscript") or []), "listReadAt": read_at, "builtAt": result.get("builtAt")}
    queue = []
    for s in sessions:
        w = s.get("waitsOnYou")
        if not w or not w.get("ask") or not parse_ts(w.get("at")):
            continue
        step = (s.get("stoppedHere") or {}).get("step")
        queue.append({
            "id": "session-" + str(s["id"])[-12:], "title": w["ask"], "short": trim(f"{s['title']}: {w['ask']}", 60),
            "what": (s.get("stoppedHere") or {}).get("recap") or w["ask"],
            "askedOn": w["at"][:10], "askedOnSource": f"the chat of {s['title']}, its last wrap-up",
            "after": f"{s['title']} goes on" + (f" with: {step}" if step else "."), "group": "sessions",
            "session": s["title"], "sessionId": s["id"], "blocked": bool(w.get("blocked")),
        })
    return sessions, info, queue


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        sys.exit(1)
    pr = args[args.index("--projects") + 1] if "--projects" in args else None
    r = update(args[0], args[1], projects_root=pr)
    print(json.dumps({"sessions": len(r["sessions"]), "unmatched": len(r["unmatched"]), "skippedPrivate": r["skippedPrivate"], "parsedLines": r["parsedLines"]}))
