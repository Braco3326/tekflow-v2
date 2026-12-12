"""Unit tests for sessions_road.py (per-session roads read from local chat transcripts). Stdlib only.

Run:  python3 test_sessions_road.py      (Windows: py -3 test_sessions_road.py)
Fixtures are small fake transcripts written to a temporary folder; no real chat is read.
"""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import sessions_road as sr  # noqa: E402

NOW = dt.datetime(2026, 3, 20, 12, 0, tzinfo=dt.timezone.utc)
CWD = "/work/demo"


def T(day, hh=10, mm=0, ss=0):
    return f"2026-03-{day:02d}T{hh:02d}:{mm:02d}:{ss:02d}.000Z"


def owner(text, at):
    return {"type": "user", "timestamp": at, "cwd": CWD, "origin": {"kind": "human"}, "turnOrigin": "human", "message": {"role": "user", "content": text}}


def relay(text, at):
    return {"type": "user", "timestamp": at, "cwd": CWD, "turnOrigin": "peer", "message": {"role": "user", "content": text}}


def tool(name, inp, at, side=False):
    return {"type": "assistant", "timestamp": at, "cwd": CWD, "isSidechain": side,
            "message": {"content": [{"type": "tool_use", "name": "mcp__x__" + name, "input": inp}]}}


def plan(items, at, scope=None, statuses=None):
    st = statuses or (["in_progress"] + ["pending"] * (len(items) - 1))
    inp = {"items": [{"content": c, "status": s} for c, s in zip(items, st)]}
    if scope:
        inp["scope"] = scope
    return tool("update_plan", inp, at)


def upd(inp, at):
    return tool("update_plan", inp, at)


def wrap(recap, at, ask=None, blocked=False):
    inp = {"recap": recap}
    if ask:
        inp["ask"] = ask
        inp["actions"] = [{"label": "Yes"}]
    if blocked:
        inp["blocked"] = True
    return tool("wrap_up", inp, at)


def title(t):
    return {"type": "custom-title", "customTitle": t}


def write(path, rows, mode="w"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode, encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write((r if isinstance(r, str) else json.dumps(r)) + "\n")
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sroad-"))
        self.proj = self.tmp / "projects" / "-work-demo"
        self.priv = self.tmp / "private"
        self.listp = self.tmp / "sessions-list.json"
        self.sessions = []
        self.private = []

    def save_list(self, folders=("secret-folder",)):
        self.listp.write_text(json.dumps({"private": self.private, "privateFolders": list(folders), "sessions": self.sessions}), encoding="utf-8")

    def session(self, sid, ttl, last, **kw):
        self.sessions.append(dict({"id": sid, "title": ttl, "cwd": CWD, "lastActivityAt": last}, **kw))

    def run_update(self, labels=None):
        self.save_list()
        return sr.update(self.listp, self.priv, projects_root=self.tmp / "projects", now=NOW, labels=labels)

    def one(self, out, sid):
        got = [s for s in out["sessions"] if s["id"] == sid]
        self.assertEqual(len(got), 1, [s["id"] for s in out["sessions"]])
        return got[0]


class Missions(Base):
    def test_split_titles_labels_and_left(self):
        write(self.proj / "aaa.jsonl", [
            title("Builder"),
            owner("build the login page please", T(18, 9)),
            plan(["Write the form", "Add tests"], T(18, 9, 1), scope="first_task"),
            upd({"advance": True}, T(18, 9, 5)),
            upd({"done": [2]}, T(18, 9, 9)),
            wrap("Login page built. Tests pass.", T(18, 9, 10)),
            owner("now add dark mode", T(19, 9)),
            plan(["Pick the colours", "Switch the theme", "Check contrast"], T(19, 9, 1)),
            upd({"done": [1], "start": 2}, T(19, 9, 3)),
        ])
        self.session("s1", "Builder", T(19, 9, 3))
        s = self.one(self.run_update(), "s1")
        m = s["missions"]
        self.assertEqual(len(m), 2)
        self.assertEqual(m[0]["state"], "done")
        self.assertEqual(m[0]["title"], "build the login page please")
        self.assertEqual(m[0]["openedBy"], "you")
        self.assertEqual(m[0]["label"], "Login page built")
        self.assertEqual((m[0]["done"], m[0]["total"]), (2, 2))
        self.assertEqual(m[1]["state"], "open")
        self.assertEqual(m[1]["title"], "now add dark mode")
        self.assertEqual(m[1]["label"], "Pick the colours")
        self.assertEqual([t["status"] for t in m[1]["tasks"]], ["completed", "in_progress", "pending"])
        self.assertEqual(s["left"], ["Switch the theme", "Check contrast"])
        self.assertEqual(s["stoppedHere"]["step"], "Switch the theme")
        self.assertEqual(s["stoppedHere"]["recap"], "Login page built.")
        self.assertFalse(s["paused"])

    def test_continuation_extends_and_dedupes(self):
        write(self.proj / "aaa.jsonl", [
            owner("ship the export", T(18)),
            plan(["Write export", "Test export"], T(18, 10, 1), scope="first_task"),
            upd({"done": [1, 2]}, T(18, 10, 2)),
            wrap("Export works.", T(18, 10, 2, 30), ask="Write the docs too?"),
            owner("yes go on", T(18, 10, 3)),
            plan(["Test export", "Write the docs"], T(18, 10, 4), scope="continuation", statuses=["completed", "in_progress"]),
        ])
        self.session("s1", "x", T(18, 10, 4))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(len(s["missions"]), 1)
        self.assertEqual([t["text"] for t in s["missions"][0]["tasks"]], ["Write export", "Test export", "Write the docs"])
        self.assertEqual(s["left"], ["Write the docs"])

    def test_owner_request_starts_a_mission_even_when_marked_continuation(self):
        write(self.proj / "aaa.jsonl", [
            owner("first job", T(18)),
            plan(["a"], T(18, 10, 1), scope="first_task"),
            upd({"done": [1]}, T(18, 10, 2)),
            wrap("First job done.", T(18, 10, 3)),
            owner("please also check the footer", T(18, 11)),
            plan(["Check footer"], T(18, 11, 1), scope="continuation"),
        ])
        self.session("s1", "x", T(18, 11, 1))
        s = self.one(self.run_update(), "s1")
        self.assertEqual([m["state"] for m in s["missions"]], ["done", "open"])
        self.assertEqual(s["missions"][1]["title"], "please also check the footer")

    def test_relayed_message_with_continuation_extends(self):
        write(self.proj / "aaa.jsonl", [
            owner("first job", T(18)),
            plan(["a", "b"], T(18, 10, 1), scope="first_task"),
            relay("status please", T(18, 11)),
            plan(["b", "c"], T(18, 11, 1), scope="continuation", statuses=["in_progress", "pending"]),
        ])
        self.session("s1", "x", T(18, 11, 1))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(len(s["missions"]), 1)

    def test_meta_relayed_message_is_a_request(self):
        r = relay("Another Claude session sent a message: <agent-message>check the menu</agent-message>", T(18, 11))
        r["isMeta"] = True
        write(self.proj / "aaa.jsonl", [owner("job", T(18)), plan(["a"], T(18, 10, 1), scope="first_task"), r,
                                        plan(["Check the menu"], T(18, 11, 1), scope="new_task")])
        self.session("s1", "x", T(18, 11, 1))
        s = self.one(self.run_update(), "s1")
        self.assertEqual([m["openedBy"] for m in s["missions"]], ["you", "another session"])

    def test_replaced_steps_are_dropped_not_left(self):
        write(self.proj / "aaa.jsonl", [
            owner("job", T(18)),
            plan(["a", "b", "c"], T(18, 10, 1), scope="first_task"),
            upd({"done": [1]}, T(18, 10, 2)),
            plan(["d", "e"], T(18, 10, 3), scope="continuation"),
        ])
        self.session("s1", "x", T(18, 10, 3))
        s = self.one(self.run_update(), "s1")
        m = s["missions"][0]
        self.assertEqual([t["status"] for t in m["tasks"]], ["completed", "dropped", "dropped", "in_progress", "pending"])
        self.assertEqual(s["left"], ["d", "e"])
        self.assertEqual((m["done"], m["total"]), (1, 3), "dropped steps are not counted")

    def test_set_aside(self):
        write(self.proj / "aaa.jsonl", [
            owner("first job", T(18)),
            plan(["a", "b"], T(18, 10, 1), scope="first_task"),
            owner("drop that, do this", T(18, 11)),
            plan(["c"], T(18, 11, 1), scope="new_task"),
            upd({"done": [1]}, T(18, 11, 2)),
        ])
        self.session("s1", "x", T(18, 11, 2))
        s = self.one(self.run_update(), "s1")
        self.assertEqual([m["state"] for m in s["missions"]], ["set-aside", "done"])
        self.assertEqual(s["left"], [])
        self.assertIsNone(s["stoppedHere"]["step"])

    def test_paused_after_seven_quiet_days(self):
        write(self.proj / "aaa.jsonl", [
            owner("long job", T(5)),
            plan(["a", "b"], T(5, 10, 1), scope="first_task"),
        ])
        self.session("s1", "x", T(5, 10, 1))
        s = self.one(self.run_update(), "s1")
        self.assertTrue(s["paused"])
        self.assertEqual(s["pausedSince"], "2026-03-05")

    def test_waits_on_you_until_owner_answers(self):
        rows = [owner("job", T(18)), plan(["a"], T(18, 10, 1), scope="first_task"),
                wrap("Ready to ship. Waiting for you.", T(18, 10, 2), ask="Ship it now?", blocked=True)]
        write(self.proj / "aaa.jsonl", rows)
        self.session("s1", "x", T(18, 10, 2))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(s["waitsOnYou"]["ask"], "Ship it now?")
        self.assertTrue(s["waitsOnYou"]["blocked"])
        write(self.proj / "aaa.jsonl", [owner("yes", T(18, 10, 3))], mode="a")
        self.sessions[0]["lastActivityAt"] = T(18, 10, 3)
        s = self.one(self.run_update(), "s1")
        self.assertIsNone(s["waitsOnYou"])

    def test_relayed_and_automated_lines_are_not_the_owner(self):
        write(self.proj / "aaa.jsonl", [
            relay("Background (from the session that started this one): do the audit", T(18)),
            plan(["Audit"], T(18, 10, 1)),
            owner("<task-notification>done</task-notification>", T(18, 10, 2)),
            {"type": "user", "timestamp": T(18, 10, 3), "origin": {"kind": "human"}, "message": {"content": "<side-sessions-event>x</side-sessions-event>"}},
            wrap("Audit done.", T(18, 10, 4), ask="Read it?"),
        ])
        self.session("s1", "x", T(18, 10, 4))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(s["missions"][0]["openedBy"], "another session")
        self.assertIsNone(s["missions"][0]["title"])
        self.assertIsNotNone(s["waitsOnYou"], "automated lines must not count as the owner's answer")

    def test_sidechain_lines_ignored(self):
        write(self.proj / "aaa.jsonl", [
            owner("job", T(18)),
            plan(["a"], T(18, 10, 1), scope="first_task"),
            tool("update_plan", {"items": [{"content": "sub", "status": "pending"}], "scope": "new_task"}, T(18, 10, 2), side=True),
        ])
        self.session("s1", "x", T(18, 10, 2))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(len(s["missions"]), 1)

    def test_secrets_never_leave(self):
        key = "sk-" + "a1b2c3d4e5f6g7h8i9j0k1l2m3"
        write(self.proj / "aaa.jsonl", [
            owner("use the key " + key + " for the deploy", T(18)),
            plan(["Deploy with " + key], T(18, 10, 1), scope="first_task"),
            wrap("Done with " + key + ".", T(18, 10, 2), ask="ok " + key + "?"),
        ])
        self.session("s1", "x", T(18, 10, 2))
        out = self.run_update()
        blob = json.dumps(out)
        self.assertNotIn(key, blob)
        s = self.one(out, "s1")
        self.assertIsNone(s["missions"][0]["title"])

    def test_title_is_trimmed_and_label_is_short(self):
        long = "please " + "really " * 40 + "finish"
        write(self.proj / "aaa.jsonl", [owner(long, T(18)), plan(["one two three four five six seven eight nine ten"], T(18, 10, 1), scope="first_task")])
        self.session("s1", "x", T(18, 10, 1))
        m = self.one(self.run_update(labels={}), "s1")["missions"][0]
        self.assertLessEqual(len(m["title"]), 140)
        self.assertLessEqual(len(m["label"].rstrip("…").split()), 8)

    def test_label_override(self):
        write(self.proj / "aaa.jsonl", [owner("x", T(18)), plan(["a"], T(18, 10, 1), scope="first_task")])
        self.session("s1", "x", T(18, 10, 1))
        mid = self.one(self.run_update(), "s1")["missions"][0]["id"]
        m = self.one(self.run_update(labels={mid: "My own name"}), "s1")["missions"][0]
        self.assertEqual(m["label"], "My own name")

    def test_no_plans_gives_older_stops(self):
        write(self.proj / "aaa.jsonl", [owner("look at the logo", T(18)), wrap("Logo checked. Two fixes.", T(18, 10, 1))])
        self.session("s1", "x", T(18, 10, 1))
        s = self.one(self.run_update(), "s1")
        self.assertEqual(s["missions"], [])
        self.assertTrue(s["older"])
        self.assertEqual([x["kind"] for x in s["stops"]], ["you", "recap"])


class Mapping(Base):
    def test_given_title_time_chain_and_unmatched(self):
        write(self.proj / "given.jsonl", [owner("a", T(18)), plan(["a"], T(18, 10, 1), scope="first_task")])
        write(self.proj / "bytitle.jsonl", [title("Old name"), title("🧠 Designer"), owner("b", T(17)), plan(["b"], T(17, 10, 1), scope="first_task")])
        write(self.proj / "bytime.jsonl", [owner("c", T(16)), plan(["c"], T(16, 10, 1), scope="first_task")])
        write(self.proj / "earlier.jsonl", [title("Designer"), owner("d", T(17, 8)), plan(["d"], T(17, 9, 55), scope="first_task")])
        write(self.proj / "stray.jsonl", [owner("e", T(10)), plan(["e"], T(10, 10, 1), scope="first_task")])
        self.session("s-given", "Given", T(1), cli="given")
        self.session("s-title", "🧠 Designer (this session)", "live")
        self.session("s-time", "No evidence", T(16, 10, 1))
        out = self.run_update()
        self.assertEqual(self.one(out, "s-given")["matchedBy"], "given")
        t = self.one(out, "s-title")
        self.assertEqual(t["matchedBy"], "title")
        self.assertEqual(len(t["missions"]), 2, "the earlier chained transcript adds its mission")
        self.assertEqual(self.one(out, "s-time")["matchedBy"], "time")
        self.assertEqual([u["transcript"] for u in out["unmatched"]], ["stray"])
        self.assertEqual(out["sessions"][0]["id"], "s-title", "most recent first; live counts as now")

    def test_overlapping_same_title_is_not_chained(self):
        write(self.proj / "main.jsonl", [title("Boss"), owner("a", T(17)), plan(["a"], T(19, 10, 1), scope="first_task")])
        write(self.proj / "fork.jsonl", [title("Boss"), owner("b", T(18)), plan(["b"], T(18, 10, 1), scope="first_task")])
        self.session("s1", "Boss", "live")
        out = self.run_update()
        self.assertEqual(len(self.one(out, "s1")["missions"]), 1)
        self.assertEqual([u["transcript"] for u in out["unmatched"]], ["fork"])


class Private(Base):
    def test_private_by_folder_and_id_are_never_parsed(self):
        write(self.proj / "mine.jsonl", [owner("a", T(18)), plan(["a"], T(18, 10, 1), scope="first_task")])
        pf = write(self.proj / "cvwork.jsonl", [{"type": "system", "cwd": "/srv/projects/secret-folder/x"}, owner("private words", T(18)), plan(["p"], T(18, 10, 1), scope="first_task")])
        pid = write(self.proj / "personal.jsonl", [owner("private too", T(18)), plan(["q"], T(18, 10, 1), scope="first_task")])
        self.private = ["s-personal"]
        self.session("s-mine", "Mine", T(18, 10, 1))
        self.session("s-personal", "Personal", T(18, 10, 1), cli="personal")
        opened = []
        real = sr._first_cwd

        def spy(p, *a, **k):
            opened.append(Path(p).stem)
            return real(p, *a, **k)
        sr._first_cwd = spy
        try:
            out = self.run_update()
        finally:
            sr._first_cwd = real
        self.assertNotIn("personal", opened, "a private id is skipped before the file is opened")
        ids = [s["id"] for s in out["sessions"]]
        self.assertEqual(ids, ["s-mine"])
        blob = json.dumps(out) + (self.priv / "sessions.json").read_text(encoding="utf-8") + (self.priv / "sessions-index.json").read_text(encoding="utf-8")
        self.assertNotIn("private words", blob)
        self.assertNotIn("private too", blob)
        self.assertEqual(out["skippedPrivate"], 2)
        self.assertNotIn("cvwork", [u["transcript"] for u in out["unmatched"]])
        self.assertTrue(pf.exists() and pid.exists())


class Incremental(Base):
    def test_only_appended_lines_are_parsed_and_partial_lines_wait(self):
        f = write(self.proj / "aaa.jsonl", [title("x"), owner("job", T(18)), plan(["a", "b"], T(18, 10, 1), scope="first_task")])
        self.session("s1", "x", T(18, 10, 1))
        out = self.run_update()
        self.assertEqual(out["parsedLines"], 3)
        idx = json.loads((self.priv / "sessions-index.json").read_text(encoding="utf-8"))
        self.assertEqual(idx["files"]["aaa"]["offset"], f.stat().st_size)
        out = self.run_update()
        self.assertEqual(out["parsedLines"], 0, "nothing new, nothing parsed")
        with open(f, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(upd({"advance": True}, T(18, 10, 2))) + "\n")
            fh.write(json.dumps(wrap("Half done.", T(18, 10, 3)))[:30])  # a line still being written
        out = self.run_update()
        self.assertEqual(out["parsedLines"], 1)
        s = self.one(out, "s1")
        self.assertEqual(s["left"], ["b"])
        with open(f, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(wrap("Half done.", T(18, 10, 3)))[30:] + "\n")
        out = self.run_update()
        self.assertEqual(out["parsedLines"], 1)
        self.assertEqual(self.one(out, "s1")["stoppedHere"]["recap"], "Half done.")

    def test_truncated_or_rewritten_file_is_parsed_again(self):
        f = write(self.proj / "aaa.jsonl", [title("x"), owner("job", T(18)), plan(["a"], T(18, 10, 1), scope="first_task"),
                                            owner("job two", T(18, 11)), plan(["b"], T(18, 11, 1), scope="new_task")])
        self.session("s1", "x", T(18, 11, 1))
        self.assertEqual(len(self.one(self.run_update(), "s1")["missions"]), 2)
        write(f, [title("x"), owner("fresh", T(18, 12)), plan(["z"], T(18, 12, 1), scope="first_task")])
        out = self.run_update()
        s = self.one(out, "s1")
        self.assertEqual([m["title"] for m in s["missions"]], ["fresh"])
        self.assertEqual(out["parsedLines"], 3)

    def test_same_size_rewrite_is_detected(self):
        f = write(self.proj / "aaa.jsonl", [owner("job A", T(18)), plan(["a"], T(18, 10, 1), scope="first_task")])
        self.session("s1", "x", T(18, 10, 1))
        self.run_update()
        write(f, [owner("job B", T(18)), plan(["b"], T(18, 10, 1), scope="first_task")])
        s = self.one(self.run_update(), "s1")
        self.assertEqual(s["missions"][0]["title"], "job B")


class SharedFilters(unittest.TestCase):
    def test_filters_match_track(self):
        try:
            import track
        except ImportError:
            self.skipTest("no track.py next to this file")
        if hasattr(track, "SECRET_RE"):
            self.assertEqual(sr.SECRET_RE.pattern, track.SECRET_RE.pattern)
        if hasattr(track, "AUTOMATED_RE"):
            self.assertEqual(sr.AUTOMATED_RE.pattern, track.AUTOMATED_RE.pattern)


if __name__ == "__main__":
    unittest.main(verbosity=2)
