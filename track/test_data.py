"""Check a project's [track] data: rebuilds page/data.json and checks every field page/index.html reads.

Run:  python3 test_data.py <track folder>   (Windows: py -3)      (for example: _tekflow/track)
Fails, naming the line, when a TIMELINE.md line has no short label (add it to narrative.json « timelineShort »).
"""
import json, re, sys, unittest
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import build_data  # noqa: E402

ISO = re.compile(r"^\d{4}-\d\d-\d\d$")
KINDS = {"live", "mission", "ruling", "rule", "incident", "milestone"}
TD = None


def is_text(v):
    return isinstance(v, str) and v.strip() != ""


class TrackData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.missing = build_data.build(TD)
        cls.saved = json.loads((Path(TD) / "page" / "data.json").read_text(encoding="utf-8"))

    def test_saved_matches_and_page_built(self):
        self.assertEqual(self.saved["snapshot"], self.d["snapshot"])
        html = (Path(TD) / "page" / "track.html").read_text(encoding="utf-8")
        self.assertIn("window.TRACK_DATA=", html)
        self.assertNotIn("window.TRACK_DATA=", (Path(TD) / "page" / "index.html").read_text(encoding="utf-8"))

    def test_top(self):
        for k in ["updatedAt", "today", "top", "queue", "almost", "usage", "timeline", "live", "leftovers", "local", "sources", "groups", "kindWords"]:
            self.assertIn(k, self.d, k)
        t = self.d["top"]
        for k in ["progress", "waiting", "daysSinceRelease"]:
            self.assertIn("value", t[k])
            self.assertIn("prev", t[k])
        self.assertTrue(is_text(t["progress"]["label"]))
        self.assertEqual(t["waiting"]["value"], len(self.d["queue"]))

    def test_queue(self):
        q = self.d["queue"]
        for it in q:
            for k in ["title", "what", "askedOn", "after", "short"]:
                self.assertTrue(is_text(it.get(k)), f"{it.get('title')} missing {k}")
            self.assertRegex(it["askedOn"], ISO)
            self.assertLessEqual(len(it["short"]), 60)
            self.assertIn(it["group"], {"quick", "choice", "only-you", "sessions"})
        self.assertEqual([i["askedOn"] for i in q], sorted(i["askedOn"] for i in q), "oldest first")

    def test_timeline_labels(self):
        self.assertEqual(self.missing, [], "lines without a short label (add them to narrative.json timelineShort)")
        for e in self.d["timeline"]["events"]:
            self.assertTrue(is_text(e.get("label")), e["what"])
            self.assertLessEqual(len(e["label"]), 48, e["label"])
            self.assertRegex(e["date"], ISO)
            self.assertIn(e["kind"], KINDS)
        dates = [e["date"] for e in self.d["timeline"]["events"]]
        self.assertEqual(dates, sorted(dates))

    def test_usage_and_sources(self):
        for b in self.d["usage"]:
            self.assertTrue(b["value"] is None or isinstance(b["value"], (int, float)))
        for s in self.d["sources"]:
            self.assertTrue(is_text(s["figure"]) and is_text(s["from"]))


    def test_sessions(self):
        ss = self.d.get("sessions")
        self.assertIsInstance(ss, list)
        lst = build_data.rd(Path(TD) / "private" / "sessions-list.json", {}) or {}
        private = set(lst.get("private") or [])
        for s in ss:
            for k in ["id", "title", "missions", "stoppedHere", "left", "paused", "older"]:
                self.assertIn(k, s, f"{s.get('title')} missing {k}")
            self.assertNotIn(s["id"], private, "a private session is on the page")
            self.assertNotIn("transcripts", s)
            for m in s["missions"]:
                self.assertIn(m["state"], {"done", "open", "set-aside"})
                self.assertTrue(is_text(m["label"]))
                for t in m["tasks"]:
                    self.assertIn(t["status"], {"completed", "in_progress", "pending", "dropped"})

        def walk(v):
            if isinstance(v, str):
                yield v
            elif isinstance(v, dict):
                for k, x in v.items():
                    if k not in ("id", "sessionId"):  # app session ids are long but not secret
                        yield from walk(x)
            elif isinstance(v, list):
                for x in v:
                    yield from walk(x)
        self.assertEqual([t[:40] for t in walk(ss) if build_data.sessions_road.SECRET_RE.search(t)], [])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    TD = sys.argv.pop(1)
    unittest.main(verbosity=2)
