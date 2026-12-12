"""Unit tests for the generic [track] (stdlib only).

Run:  python3 test_track.py      (Windows: py -3 test_track.py)
"""
import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import track  # noqa: E402
import build_data  # noqa: E402


def git(cwd, *a, date=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    return subprocess.run(["git", "-C", str(cwd), *a], env=env, capture_output=True, text=True, check=True).stdout


def write(p, text):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def jsonl(path, rows):
    write(path, "\n".join(json.dumps(r) for r in rows) + "\n")


def git_repo():
    d = Path(tempfile.mkdtemp(prefix="tf-track-"))
    git(d, "init", "-q", "-b", "main")
    write(d / "README.md", "# demo\n")
    git(d, "add", "README.md")
    git(d, "commit", "-qm", "first", date="2026-01-05T10:00:00")
    git(d, "checkout", "-qb", "feature")
    write(d / "a.txt", "a\n")
    git(d, "add", "a.txt")
    git(d, "commit", "-qm", "feature work", date="2026-01-06T10:00:00")
    git(d, "checkout", "-q", "main")
    git(d, "merge", "-q", "--no-ff", "feature", "-m", "Merge branch 'feature'", date="2026-01-07T10:00:00")
    git(d, "tag", "v1.0")
    return d


class TranscriptDir(unittest.TestCase):
    def test_windows_path_with_space(self):
        self.assertEqual(track.transcript_dir("X:" + "\\" + "My Proj", home=Path("/h")), Path("/h") / ".claude" / "projects" / "X--My-Proj")

    def test_posix_path_with_dot(self):
        self.assertEqual(track.transcript_dir("/".join(["", "home", "u", "my.proj"]), home=Path("/h")).name, "-home-u-my-proj")

    def test_config_dir_env_wins(self):
        old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(Path("/cfg"))
        try:
            self.assertEqual(track.transcript_dir("/p", home=Path("/h")).parent, Path("/cfg") / "projects")
        finally:
            if old is None:
                del os.environ["CLAUDE_CONFIG_DIR"]
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = old


class Quotes(unittest.TestCase):
    def test_user_lines_only_verbatim_and_safe(self):
        d = Path(tempfile.mkdtemp())
        f = d / "s1.jsonl"
        jsonl(f, [
            {"type": "user", "timestamp": "2026-01-05T09:00:00Z", "message": {"role": "user", "content": "keep it simple, ship on friday"}},
            {"type": "assistant", "timestamp": "2026-01-05T09:01:00Z", "message": {"content": [{"type": "text", "text": "assistant words"}]}},
            {"type": "user", "timestamp": "2026-01-05T09:02:00Z", "message": {"content": [{"type": "tool_result", "content": "tool output"}]}},
            {"type": "user", "isMeta": True, "timestamp": "2026-01-05T09:03:00Z", "message": {"content": "meta line"}},
            {"type": "user", "timestamp": "2026-01-05T09:04:00Z", "message": {"content": "my key is sk-abcdefghijklmnopqrstuvwxyz123456"}},
            {"type": "user", "timestamp": "2026-01-05T09:05:00Z", "message": {"content": "<system-reminder>hidden</system-reminder>"}},
            {"type": "user", "timestamp": "2026-01-05T09:06:00Z", "message": {"content": [{"type": "text", "text": "<system-reminder>x</system-reminder>the logo stays blue"}]}},
            "not json",
        ])
        q = track.extract_quotes([f])
        texts = [x["text"] for x in q]
        self.assertEqual(texts, ["keep it simple, ship on friday", "the logo stays blue"])
        self.assertEqual(q[0]["date"], "2026-01-05")


class Backfill(unittest.TestCase):
    def test_git_first_commit_merge_tag(self):
        evs = track.git_backfill(git_repo())
        kinds = {(e["kind"], e["what"].split(":")[0]) for e in evs}
        self.assertIn(("milestone", "Project started"), kinds)
        self.assertTrue(any(e["kind"] == "live" and "v1.0" in e["what"] for e in evs))
        self.assertTrue(any(e["kind"] == "milestone" and e["what"].startswith("Merged") for e in evs))
        self.assertEqual(min(e["date"] for e in evs), "2026-01-05")

    def test_no_git_gives_nothing(self):
        self.assertEqual(track.git_backfill(Path(tempfile.mkdtemp())), [])

    def test_control_files(self):
        c = Path(tempfile.mkdtemp()) / "_tekflow"
        write(c / "LEDGER.md", "| # | Date | What changed |\n|---|---|---|\n| 1 | 2026-02-01 | First public version | main@abc |\n")
        write(c / "rulings" / "2026-02-02.md", "# Owner rulings\n\n- colours: « keep the blue » → creative compass\n- <topic>: « <the owner's exact words> » → x\n")
        write(c / "plans" / "2026-02-03-login-plan.md", "# plan\n")
        write(c / "owner-questions" / "2026-02-04.md", "| ID | Named question | Options | Recommendation (why) | Why it matters | Who waits | Asked | Answer |\n|---|---|---|---|---|---|---|---|\n| Q1 | Which font for titles? | A / B | A | brand | Creative | 2026-02-04 | |\n| Q2 | Price? | 5 / 9 | 9 | money | Data | 2026-02-04 | 9, said on 2026-02-05 |\n")
        evs = track.control_events(c)
        self.assertTrue(any(e["kind"] == "live" and e["date"] == "2026-02-01" for e in evs))
        rul = [e for e in evs if e["kind"] == "ruling"]
        self.assertEqual(len(rul), 1)
        self.assertEqual(rul[0]["quote"], "keep the blue")
        self.assertTrue(any(e["date"] == "2026-02-03" and "login" in e["what"] for e in evs))
        q = track.queue_from_control(c)
        self.assertEqual([x["title"] for x in q], ["Which font for titles?"])
        self.assertEqual(q[0]["askedOn"], "2026-02-04")
        self.assertLessEqual(len(q[0]["short"]), 60)

    def test_short_label(self):
        self.assertLessEqual(len(track.short_label("x" * 200)), 48)
        self.assertEqual(track.short_label("Release v1.0"), "Release v1.0")


class InitAndRefresh(unittest.TestCase):
    def run_init(self, root, home):
        os.environ["TRACK_HOME"] = str(home)
        try:
            return track.init(root, answers={"progress": {"label": "features", "source": "manual", "done": 3, "total": 10}})
        finally:
            del os.environ["TRACK_HOME"]

    def test_git_project_first_run(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        jsonl(track.transcript_dir(root, home=home) / "abc.jsonl", [{"type": "user", "timestamp": "2026-01-04T08:00:00Z", "message": {"content": "let us build the demo"}}])
        out = self.run_init(root, home)
        td = Path(out["trackDir"])
        self.assertEqual(td, root / "_tekflow" / "track")
        for p in ["TIMELINE.md", "narrative.json", "track.config.json", "page/index.html", "page/data.json", "page/track.html", "private/.gitignore", "private/quotes.json"]:
            self.assertTrue((td / p).exists(), p)
        self.assertEqual((td / "private" / ".gitignore").read_text(encoding="utf-8").strip(), "*")
        self.assertIn("_tekflow/track/private/", (root / ".gitignore").read_text(encoding="utf-8"))
        self.assertEqual(len(list((td / "private" / "snapshots").glob("*.json"))), 1)
        tl = (td / "TIMELINE.md").read_text(encoding="utf-8")
        self.assertIn("2026-01-04", tl)  # first Claude session, from the transcript
        self.assertIn("Project started", tl)
        quotes = json.loads((td / "private" / "quotes.json").read_text(encoding="utf-8"))
        self.assertEqual(quotes[0]["text"], "let us build the demo")
        data = json.loads((td / "page" / "data.json").read_text(encoding="utf-8"))
        self.assertEqual(data["top"]["progress"]["value"], 3)
        self.assertEqual(data["top"]["progress"]["total"], 10)
        for e in data["timeline"]["events"]:
            self.assertTrue(e.get("label"), e)
            self.assertLessEqual(len(e["label"]), 48)
        html = (td / "page" / "track.html").read_text(encoding="utf-8")
        self.assertIn("window.TRACK_DATA=", html)
        self.assertNotIn("fonts.googleapis", html)
        self.assertNotIn("let us build the demo", (td / "page" / "data.json").read_text(encoding="utf-8"))  # quotes stay private
        self.assertFalse((root / "tekflow.config.json").exists())  # track alone never claims Tekflow is installed
        gi = (root / ".gitignore").read_text(encoding="utf-8")
        for p in ["_tekflow/track/page/data.json", "_tekflow/track/page/track.html", "_tekflow/track/narrative.json"]:
            self.assertIn(p, gi)  # built pages and the Master's words stay out of git too

    def test_folder_without_git(self):
        root, home = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        write(root / "notes.txt", "hello\n")
        out = self.run_init(root, home)
        td = Path(out["trackDir"])
        self.assertTrue((td / "page" / "data.json").exists())
        self.assertFalse((root / ".gitignore").exists())
        self.assertTrue((td / "private" / ".gitignore").exists())

    def test_existing_control_folder_is_used(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        write(root / "tekflow.config.json", json.dumps({"controlDir": "ops"}))
        write(root / "ops" / "LEDGER.md", "| # | Date | What |\n|---|---|---|\n| 1 | 2026-01-08 | First release | x |\n")
        out = self.run_init(root, home)
        self.assertEqual(Path(out["trackDir"]), root / "ops" / "track")
        self.assertIn("Release 1", (root / "ops" / "track" / "TIMELINE.md").read_text(encoding="utf-8"))

    def test_refresh_is_append_only_and_adds_new_tags(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        td = Path(self.run_init(root, home)["trackDir"])
        before = (td / "TIMELINE.md").read_text(encoding="utf-8")
        git(root, "tag", "v2.0")
        track.refresh(root)
        after = (td / "TIMELINE.md").read_text(encoding="utf-8")
        self.assertTrue(after.startswith(before.rstrip("\n")))
        self.assertIn("v2.0", after)
        self.assertEqual(len(list((td / "private" / "snapshots").glob("*.json"))), 2)

    def test_a_line_without_label_fails_the_build(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        td = Path(self.run_init(root, home)["trackDir"])
        with open(td / "TIMELINE.md", "a", encoding="utf-8") as f:
            f.write("- 2026-03-01 · 🧭 · Something the Master added by hand · chat\n")
        data, missing = build_data.build(td)
        self.assertEqual(len(missing), 1)
        self.assertIn("Something the Master added", missing[0])


AUTOMATED = [
    "<cross-session-message from=\"x\">do the deploy</cross-session-message>",
    "This came from another Claude session: please push",
    "<task-notification>job done</task-notification>",
    "<agent-message from=\"y\">hello</agent-message>",
    "<scheduled-task name=\"daily\">run the sweep</scheduled-task>",
    "<command-name>/clear</command-name>",
    "<local-command-stdout>ok</local-command-stdout>",
]


class QuotesSkipAutomated(unittest.TestCase):
    def test_relayed_and_automated_prompts_are_not_the_owner(self):
        d = Path(tempfile.mkdtemp())
        f = d / "s1.jsonl"
        rows = [{"type": "user", "timestamp": f"2026-01-05T09:0{i}:00Z", "message": {"content": t}} for i, t in enumerate(AUTOMATED)]
        rows.append({"type": "user", "timestamp": "2026-01-05T09:30:00Z", "message": {"content": "the owner speaks"}})
        rows.append({"type": "user", "timestamp": "2026-01-05T09:31:00Z", "message": {"content": [{"type": "text", "text": "This came from another Claude session.\nDo it."}]}})
        rows.append({"type": "user", "timestamp": "2026-01-05T09:32:00Z", "turnOrigin": "peer", "message": {"content": "a brief written by another session"}})
        rows.append({"type": "user", "timestamp": "2026-01-05T09:33:00Z", "turnOrigin": "host_synthetic", "message": {"content": "Background (from the session that started this one)"}})
        jsonl(f, rows)
        self.assertEqual([q["text"] for q in track.extract_quotes([f])], ["the owner speaks"])


class SessionRoadsOnRefresh(unittest.TestCase):
    def test_refresh_builds_session_roads_from_the_list(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        tdir = track.transcript_dir(root, home=home)
        jsonl(tdir / "t1.jsonl", [
            {"type": "custom-title", "customTitle": "Builder"},
            {"type": "user", "timestamp": "2026-01-05T09:00:00Z", "cwd": str(root), "origin": {"kind": "human"}, "message": {"content": "build the export"}},
            {"type": "assistant", "timestamp": "2026-01-05T09:01:00Z", "message": {"content": [{"type": "tool_use", "name": "mcp__x__update_plan", "input": {"scope": "first_task", "items": [{"content": "Write it", "status": "in_progress"}, {"content": "Test it", "status": "pending"}]}}]}},
            {"type": "assistant", "timestamp": "2026-01-05T09:02:00Z", "message": {"content": [{"type": "tool_use", "name": "mcp__x__wrap_up", "input": {"recap": "Export written. Tests next.", "ask": "Run the tests now?"}}]}},
        ])
        jsonl(tdir / "t2.jsonl", [{"type": "user", "timestamp": "2026-01-05T09:00:00Z", "cwd": str(root), "message": {"content": "my own private notes"}}])
        os.environ["TRACK_HOME"] = str(home)
        try:
            out = track.init(root)
            td = Path(out["trackDir"])
            write(td / "private" / "sessions-list.json", json.dumps({"private": ["s-me"], "sessions": [
                {"id": "s-build", "title": "Builder", "cwd": str(root), "lastActivityAt": "2026-01-05T09:02:00Z"},
                {"id": "s-me", "title": "Me", "cwd": str(root), "lastActivityAt": "2026-01-05T09:00:00Z", "cli": "t2"}]}))
            out = track.refresh(root, quiet=True)
        finally:
            del os.environ["TRACK_HOME"]
        self.assertEqual(out["sessions"], 1)
        data = json.loads((td / "page" / "data.json").read_text(encoding="utf-8"))
        s = data["sessions"][0]
        self.assertEqual((s["id"], s["missions"][0]["title"]), ("s-build", "build the export"))
        self.assertEqual(s["waitsOnYou"]["ask"], "Run the tests now?")
        self.assertIn("session-", " ".join(q["id"] for q in data["queue"]))
        self.assertNotIn("my own private notes", json.dumps(data) + (td / "private" / "sessions.json").read_text(encoding="utf-8"))
        self.assertIn("window.TRACK_DATA=", (td / "page" / "track.html").read_text(encoding="utf-8"))

    def test_refresh_without_a_list_says_so(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        os.environ["TRACK_HOME"] = str(home)
        try:
            track.init(root)
            out = track.refresh(root, quiet=True)
        finally:
            del os.environ["TRACK_HOME"]
        self.assertEqual(out["sessions"], 0)
        self.assertTrue(out["sessionsNote"])


class Options(unittest.TestCase):
    def test_answers_file_and_usage_file(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        a = write(Path(tempfile.mkdtemp()) / "answers.json", json.dumps({"progress": {"label": "chapters", "source": "manual", "done": 2, "total": 5}}))
        u = write(Path(tempfile.mkdtemp()) / "usage.json", json.dumps([{"label": "of the week", "value": 40}]))
        os.environ["TRACK_HOME"] = str(home)
        try:
            self.assertEqual(track.main(["init", "--project", str(root), "--answers-file", str(a)]), 0)
            self.assertEqual(track.main(["refresh", "--project", str(root), "--usage-file", str(u)]), 0)
        finally:
            del os.environ["TRACK_HOME"]
        data = json.loads((root / "_tekflow" / "track" / "page" / "data.json").read_text(encoding="utf-8"))
        self.assertEqual(data["top"]["progress"]["value"], 2)
        snap = sorted((root / "_tekflow" / "track" / "private" / "snapshots").glob("*.json"))[-1]
        self.assertEqual(json.loads(snap.read_text(encoding="utf-8"))["usage"][0]["value"], 40)


class RulingQuotesStayPrivate(unittest.TestCase):
    def test_ruling_words_are_candidates_only(self):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        write(root / "_tekflow" / "rulings" / "2026-02-02.md", "- colours: « keep the blue » → creative compass\n")
        os.environ["TRACK_HOME"] = str(home)
        try:
            out = track.init(root)
        finally:
            del os.environ["TRACK_HOME"]
        td = Path(out["trackDir"])
        narr = json.loads((td / "narrative.json").read_text(encoding="utf-8"))
        self.assertFalse(narr.get("timelineQuotes"))  # only the Master copies quotes into the page
        cands = json.loads((td / "private" / "quote-candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(cands[0]["quote"], "keep the blue")
        self.assertNotIn("keep the blue", (td / "page" / "data.json").read_text(encoding="utf-8"))


class TranscriptFolders(unittest.TestCase):
    def test_long_path_shortened_by_claude_code_is_found_by_prefix(self):
        home = Path(tempfile.mkdtemp())
        if os.name == "nt":
            home = Path("\\\\?\\" + str(home))  # this test's own folder is longer than the old Windows path limit
        project = "/" + "/".join(["very-long-folder-name-%02d" % i for i in range(12)])
        enc = re.sub(r"[^A-Za-z0-9]", "-", project)
        self.assertGreater(len(enc), 200)
        short = home / ".claude" / "projects" / (enc[:200] + "-abc123")
        short.mkdir(parents=True)
        self.assertEqual(track.transcript_dirs(project, home=home), [short])

    def test_sessions_started_in_a_subfolder_are_included(self):
        home = Path(tempfile.mkdtemp())
        base = home / ".claude" / "projects"
        (base / "-p-app").mkdir(parents=True)
        jsonl(base / "-p-app-web" / "s.jsonl", [{"type": "user", "cwd": "/p/app/web"}])
        jsonl(base / "-p-app-site" / "s.jsonl", [{"type": "user", "cwd": "/p/app-site"}])  # a sibling project with a dash: never read
        (base / "-p-apple").mkdir()
        got = track.transcript_dirs("/p/app", home=home)
        self.assertEqual(got, [base / "-p-app", base / "-p-app-web"])

    def test_no_folder_is_said(self):
        root, home = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        os.environ["TRACK_HOME"] = str(home)
        try:
            out = track.init(root)
        finally:
            del os.environ["TRACK_HOME"]
        self.assertIn("no transcript folder", out.get("transcriptNote", ""))


class TrackThenScaffold(unittest.TestCase):
    """[track] used first, Tekflow installed later: the control files must reach [track]."""

    def scaffold(self, root, control):
        plan = {"project": "Demo", "prefix": "Demo", "root": str(root), "controlDir": control, "date": "2026-02-04",
                "sessions": [{"key": "master", "archetype": "master"}, {"key": "brain", "archetype": "brain-technique"},
                             {"key": "creative", "archetype": "brain-creative"}, {"key": "lab", "archetype": "lab"}]}
        pf = write(Path(tempfile.mkdtemp()) / "plan.json", json.dumps(plan))
        subprocess.run(["node", str(H.parent / "flow" / "scripts" / "scaffold.mjs"), str(pf)], capture_output=True, text=True, encoding="utf-8", check=True)

    def check(self, control):
        root, home = git_repo(), Path(tempfile.mkdtemp())
        os.environ["TRACK_HOME"] = str(home)
        try:
            first = track.init(root)
            self.assertEqual(first["waiting"], 0)
            self.scaffold(root, control)
            self.assertFalse((root / "tekflow.config.json.tekflow-new").exists())
            cfg = json.loads((root / "tekflow.config.json").read_text(encoding="utf-8"))
            self.assertIn("flow", cfg["installed"])
            day = root / control / "owner-questions" / "2026-02-04.md"
            with open(day, "a", encoding="utf-8") as fh:
                fh.write("| Q1 | Which colour for titles? | A / B | A | brand | Creative | 2026-02-04 | |\n")
            out = track.refresh(root, quiet=True)
        finally:
            del os.environ["TRACK_HOME"]
        self.assertEqual(out["waiting"], 1)
        self.assertEqual(Path(out["trackDir"]), Path(first["trackDir"]))  # the track data already made is kept

    def test_same_control_folder(self):
        self.check("_tekflow")

    def test_other_control_folder(self):
        self.check("ops")


if __name__ == "__main__":
    unittest.main(verbosity=1)
