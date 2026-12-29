import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "mergecraft.py"


class TestKit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, CLI, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode != 0, fail, result.stderr)
        return result.stdout

    def test_preview_install_and_collision(self):
        for agent, parent in [("codex", ".agents/skills"), ("claude", ".claude/skills"),
                              ("antigravity", ".agents/skills"), ("portable", ".mergecraft")]:
            project = self.root / (agent + " app")
            project.mkdir()
            args = ["install", agent, "--project", project]
            self.cli(*args)
            self.assertEqual(list(project.iterdir()), [])
            self.cli(*args, "--apply")
            self.cli(*args, "--apply")
            folder = project / parent / "mergecraft"
            self.assertEqual(len(list(folder.iterdir())), 5)
            skill = folder / "SKILL.md"
            self.assertIn("name: mergecraft", skill.read_text(encoding="utf-8"))
            skill.write_text("custom")
            self.cli(*args, "--apply", fail=True)
            self.assertEqual(skill.read_text(), "custom")

    def test_no_redirect(self):
        other = self.root / "other"
        other.mkdir()
        try:
            (self.root / ".agents").symlink_to(other, target_is_directory=True)
        except OSError:
            self.skipTest("No symlink permission")
        self.cli("install", "codex", "--project", self.root, "--apply", fail=True)
        self.assertEqual(list(other.iterdir()), [])

    def test_evidence(self):
        repo = self.root / "example"
        repo.mkdir()
        self.root = repo

        def git(*args):
            subprocess.run(["git", "-c", "user.name=Example", "-c",
                            "user.email=example@example.invalid", "-c",
                            "commit.gpgsign=false", *args], cwd=repo,
                           check=True, capture_output=True)

        git("init")
        file = repo / "fixture"
        file.write_text("base\n")
        git("add", "fixture")
        git("commit", "-m", "base")
        git("tag", "base")
        cmd = ["check", "--base", "base"]
        self.cli(*cmd, fail=True)
        file.write_text("fixed\n")
        git("commit", "-am", "change")
        snapshot = json.loads(self.cli(*cmd))
        notes = repo.parent / "notes.json"
        notes.write_text(json.dumps(snapshot))
        cmd += ["--notes", notes]
        self.cli(*cmd, fail=True)
        notes.write_text(json.dumps({k: v or "verified in fixture" for k, v in snapshot.items()}))
        self.cli(*cmd)
        file.write_text("dirty")
        self.cli(*cmd, fail=True)
        git("commit", "-am", "new version")
        self.cli(*cmd, fail=True)
