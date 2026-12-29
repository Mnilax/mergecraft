import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
CLI = ROOT / "mergecraft.py"


class DashboardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.target = self.folder / "result.local.html"

    def run_cli(self, *args, data=b"", fail=False):
        result = subprocess.run([sys.executable, CLI, "dashboard", *args], cwd=self.folder,
                                input=data, capture_output=True)
        self.assertEqual(result.returncode != 0, fail, result.stderr)
        self.assertNotIn(b"hidden-example", result.stderr + result.stdout)
        self.assertNotIn(str(self.folder).encode(), result.stderr + result.stdout)
        return result

    def report(self, *args, data=b""):
        self.run_cli(*args, "-o", self.target, data=data)
        page = self.target.read_text(encoding="utf-8")
        payload = re.search(r'<script id="data" type="application/json">(.*?)</script>', page)
        script = re.search(r"<script>(.*?)</script>", page, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", page)
        self.assertIn("connect-src 'none'", page)
        self.assertNotRegex(page, r"<(?:img|script|iframe)\s+src=")
        self.assertNotIn("hidden-example", page)
        self.assertNotIn(str(self.folder), page)
        return json.loads(payload[1]), page

    def test_synthetic_demo_combines_three_tools(self):
        data, _ = self.report("--demo")
        self.assertTrue(data["demo"] and data["history"])
        self.assertEqual(data["scout"]["merged_pct_of_decided"], 80)
        self.assertEqual(data["tests"]["fixed"], 1)
        self.assertEqual(len(data["rows"]), 12)
        self.assertEqual(sum(r["changed"] for r in data["rows"]), 5)

    def test_masked_report_contains_no_original_identifiers(self):
        row = dict(number=12345678, title="hidden-example", state="OPEN",
                   headRefOid="ab" * 20, url="https://github.com/hidden-example/project/pull/12345678",
                   statusCheckRollup=[{"state": "SUCCESS", "context": "hidden-example"}])
        data, page = self.report("-", data=json.dumps([row]).encode())
        for marker in (row["headRefOid"], str(row["number"]), row["url"]):
            self.assertNotIn(marker, page)
        self.assertEqual(data["rows"][0]["ci"], "Passed")
        self.assertEqual(data["rows"][0]["title"], "")
        self.assertIsNone(data["scout"])
        self.assertIsNone(data["tests"])
        self.assertFalse(data["history"])

    def test_opt_in_details_are_text_and_preserve_unicode(self):
        title = 'Résumé <script>sample</script> & "quotes" ☕'
        row = dict(number=15, title=title, state="OPEN", author="hidden-example",
                   url="https://github.com/example/test/pull/15", body="hidden-example")
        data, page = self.report("-", "--details", data=json.dumps([row]).encode())
        self.assertNotIn("<script>sample", page)
        self.assertEqual(data["rows"][0]["title"], title)
        self.assertEqual(data["rows"][0]["project"], "example/test")
        self.assertNotIn(row["url"], page)

    def test_reports_use_current_data_with_optional_inputs(self):
        data, _ = self.report(EXAMPLES / "queue.json", "--previous", EXAMPLES / "queue.json",
                              "--cohort", EXAMPLES / "cohort.json", "--since", "2026-03-01",
                              "--until", "2026-03-31", "--compare", EXAMPLES / "after.json",
                              EXAMPLES / "before.json")
        self.assertFalse(any(r["changed"] for r in data["rows"]))
        self.assertEqual(data["tests"]["verdict"], "review")
        self.assertEqual(data["tests"]["new_failures"], 1)
        self.assertEqual(data["scout"]["open"], 3)

    def test_invalid_args_and_inputs_do_not_create_output(self):
        for args in ((), ("--demo", "--previous", "hidden-example"), ("-", "--previous", "-"),
                     ("-", "--after-exit", "1"), ("-", "--cohort", "hidden-example"),
                     ("hidden-example",), ("--demo", "-")):
            self.run_cli(*args, "-o", self.target, data=b"[]", fail=True)
        for data in (b"hidden-example", b"[1]", b'[{"state":"OPEN","number":1,"number":2}]'):
            self.run_cli("-", "-o", self.target, data=data, fail=True)
        self.run_cli("--demo", "-o", "hidden-example.txt", fail=True)
        self.assertFalse(list(self.folder.iterdir()))

    def test_empty_utf8_bom_and_existing_files(self):
        data, _ = self.report("-", data=b"\xef\xbb\xbf[]")
        self.assertEqual(data["rows"], [])
        original = self.target.read_bytes()
        self.run_cli("--demo", "-o", self.target, fail=True)
        self.assertEqual(original, self.target.read_bytes())

    def test_default_is_private_local_filename(self):
        self.run_cli("--demo")
        self.assertEqual(list(self.folder.iterdir()), [self.folder / "mergecraft.local.html"])
