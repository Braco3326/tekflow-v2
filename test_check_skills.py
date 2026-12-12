"""Tests for check_skills.py. Run: python3 test_check_skills.py (Windows: py -3)"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import check_skills  # noqa: E402


def mk(p, text="---\nname: x\n---\n"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Find(unittest.TestCase):
    def setUp(self):
        self.home, self.proj = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())

    def test_user_project_and_plugin_skills(self):
        mk(self.home / ".claude" / "skills" / "humanizer" / "SKILL.md")
        mk(self.proj / ".claude" / "skills" / "impeccable" / "SKILL.md")
        mk(self.home / ".claude" / "plugins" / "cache" / "mkt" / "deep" / "1.0" / "skills" / "deep-scan" / "SKILL.md")
        self.assertIn("user", check_skills.find_skill("humanizer", self.home, self.proj))
        self.assertIn("project", check_skills.find_skill("impeccable", self.home, self.proj))
        self.assertIn("plugin", check_skills.find_skill("deep-scan", self.home, self.proj))
        self.assertIsNone(check_skills.find_skill("dataviz", self.home, self.proj))

    def test_superpowers_is_a_plugin(self):
        self.assertIsNone(check_skills.find_skill("superpowers", self.home, self.proj))
        mk(self.home / ".claude" / "plugins" / "installed_plugins.json", json.dumps({"version": 2, "plugins": {"superpowers@official": []}}))
        self.assertIn("plugin", check_skills.find_skill("superpowers", self.home, self.proj))

    def test_report_lists_every_needed_skill_and_never_fails(self):
        r = check_skills.report(self.home, self.proj, listed={"dataviz"})
        self.assertEqual([x["name"] for x in r], [s["name"] for s in check_skills.NEEDED])
        self.assertEqual({x["name"]: x["status"] for x in r}["dataviz"], "listed by the app")
        out = subprocess.run([sys.executable, str(H / "check_skills.py"), "--home", str(self.home), "--project", str(self.proj)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0)
        self.assertIn("missing", out.stdout)
        self.assertIn("never downloads", out.stdout)

    def test_claude_config_dir_is_honoured(self):
        cfg = Path(tempfile.mkdtemp())
        mk(cfg / "skills" / "humanizer" / "SKILL.md")
        old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(cfg)
        try:
            self.assertIn("user", check_skills.find_skill("humanizer", self.home, self.proj))
        finally:
            if old is None:
                del os.environ["CLAUDE_CONFIG_DIR"]
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = old

    def test_listed_without_a_value_does_not_crash(self):
        out = subprocess.run([sys.executable, str(H / "check_skills.py"), "--home", str(self.home), "--listed"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
