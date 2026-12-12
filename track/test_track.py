"""Unit tests for the generic [track] (stdlib only).

Run:  py -3 test_track.py      (or: python3 test_track.py)
"""
import json, os, subprocess, sys, tempfile, unittest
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
        self.assertTrue((root / "tekflow.config.json").exists())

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


if __name__ == "__main__":
    unittest.main(verbosity=1)
