import argparse
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from comparison import compare_reports, register


def report(*rows, code=0, errors=()):
    return {"exit_code": code, "unhandled_errors": list(errors),
            "tests": [{"name": name, "status": status} for name, status in rows]}


class CompareTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = report(("blank", "failed"), ("space", "passed"), code=1)
        self.head = report(("space", "passed"), ("blank", "passed"))

    def write(self, name, data):
        path = self.root / name
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8-sig")
        return path

    def cli(self, expected, *argv):
        parser = argparse.ArgumentParser()
        register(parser.add_subparsers())
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            args = parser.parse_args(["compare", *map(str, argv)])
            try:
                args.handler(args)
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(expected, code, err.getvalue())
        self.assertNotIn("private-sample", out.getvalue() + err.getvalue())
        self.assertNotIn(str(self.root), out.getvalue() + err.getvalue())
        if expected == 2:
            self.assertTrue(err.getvalue())
            self.assertEqual("", out.getvalue())
            return
        self.assertEqual("", err.getvalue())
        return json.loads(out.getvalue())

    def test_fixed_on_reordered_rows(self):
        data = compare_reports(self.base, self.head, positions=True)
        self.assertEqual(data["verdict"], "clean")
        self.assertEqual(data["fixed"], 1)
        self.assertEqual(data["positions"], {"fixed": [{"before": [1], "after": [2]}]})
        self.assertEqual(data["after"]["passed"], 2)

    def test_missing_skipped_and_renamed_are_never_fixed(self):
        after = report(("blank", "skipped"), ("space-renamed", "passed"))
        data = compare_reports(self.base, after)
        self.assertEqual(data["verdict"], "review")
        self.assertEqual(data["fixed"], 0)
        self.assertEqual(data["missing"], 1)
        self.assertEqual(data["added"], 1)
        self.assertEqual(data["untested"], 2)
        self.assertEqual(data["newly_skipped"], 1)
        self.assertNotIn("positions", data)
        changed = report(("blank", "passed"), ("space", "passed"))
        changed["tests"][0]["suite"] = "moved"
        self.assertEqual(compare_reports(self.base, changed)["missing"], 1)
        self.assertEqual(compare_reports(self.base, changed)["fixed"], 0)

    def test_after_failure_categories(self):
        data = compare_reports(self.base, report(("blank", "failed"), ("space", "error"),
                                                 ("added", "failed"), code=1))
        self.assertEqual(data["new_failures"], 2)
        self.assertEqual(data["existing_failures"], 1)
        self.assertEqual(data["verdict"], "review")
        self.assertEqual(data["after"]["errors"], 1)
        self.assertEqual(data["after"]["failed"], 2)
        self.assertFalse(data["after"]["exit_only_failure"])

    def test_duplicates_never_paired_by_order(self):
        duplicated = report(("blank", "failed"), ("blank", "passed"), ("space", "passed"))
        for before, after in [(duplicated, self.head), (self.base, duplicated)]:
            data = compare_reports(before, after)
            self.assertEqual(data["ambiguous"], 1)
            self.assertEqual(data["fixed"], 0)
            self.assertEqual(data["verdict"], "review")
        self.assertEqual(data["after"]["duplicates"], 1)

    def test_unknown_exit_empty_report_or_only_skips_need_review(self):
        for report_data in [report(), report(("only", "skipped")), {"tests": self.head["tests"]}]:
            self.assertEqual(compare_reports(report_data, report_data)["verdict"], "review")
        self.assertEqual(compare_reports(report(), self.head)["verdict"], "review")
        self.assertEqual(compare_reports(self.head, report())["verdict"], "review")

    def test_nonzero_runner_even_when_every_assertion_passes(self):
        for old, new in [(0, 1), (1, 0), (1, 1), (0, -9)]:
            data = compare_reports(dict(self.head, exit_code=old), dict(self.head, exit_code=new))
            self.assertEqual(data["verdict"], "review")
            self.assertEqual(data["before"]["exit_only_failure"], bool(old))
            self.assertEqual(data["after"]["exit_only_failure"], bool(new))
            self.assertEqual(data["new_failures"], 0)

    def test_unhandled_errors_compare_multiplicities_and_keep_details_private(self):
        first = {"name": "runner", "message": "private-sample"}
        second = {"message": "private-sample", "name": "runner"}
        a = dict(self.head, exit_code=1, unhandled_errors=[first, first, "warning"])
        b = dict(self.head, exit_code=1, unhandled_errors=[second, "different"])
        data = compare_reports(a, b)
        self.assertEqual(data["unhandled_errors"], {"existing": 1, "new": 1, "cleared": 2})
        self.assertEqual(data["before"]["unhandled_errors"], 3)
        self.assertEqual(data["verdict"], "review")
        self.assertNotIn("private-sample", json.dumps(data))
        self.assertEqual(compare_reports(a, a)["unhandled_errors"]["existing"], 3)
        self.assertEqual(compare_reports(a, a)["verdict"], "review")

    def test_vitest_with_suite_failure_or_missing_assertions(self):
        suite = {"name": "private-sample", "status": "passed",
                 "assertionResults": [{"fullName": "example", "status": "passed"}]}
        ok = {"testResults": [suite], "success": True, "numTotalTests": 1, "numPassedTests": 1}
        data = compare_reports(ok, ok, before_exit=0, after_exit=0)
        self.assertEqual(data["verdict"], "clean")
        self.assertNotIn("private-sample", json.dumps(data))
        for broken in (dict(ok, numTotalTests=2), dict(ok, success=False),
                       dict(ok, testResults=[dict(suite, status="failed")]),
                       dict(ok, testResults=[suite, dict(suite, assertionResults=[])])):
            result = compare_reports(ok, broken, before_exit=0, after_exit=0)
            self.assertEqual(result["verdict"], "review")
            self.assertTrue(result["after"]["incomplete"])

    def test_junit_namespaces_classnames_and_exit_flags(self):
        text = """<testsuites xmlns="urn:demo" tests="2">
          <testsuite name="example">
            <testcase classname="a" name="private-sample">{}</testcase>
            <testcase classname="b" name="private-sample"><system-out>private-sample</system-out></testcase>
          </testsuite>
        </testsuites>"""
        a = self.write("old.xml", text.format("<failure>private-sample</failure>"))
        b = self.write("new.xml", text.format(""))
        self.cli(1, a, b)
        data = self.cli(0, a, b, "--before-exit", 1, "--after-exit", 0, "--positions")
        self.assertEqual(data["fixed"], 1)
        self.assertEqual(data["ambiguous"], 0)
        self.assertEqual(data["positions"]["fixed"], [{"before": [1], "after": [1]}])

    def test_junit_details_preserved_and_inconsistent_totals_flagged(self):
        a = self.write("old.xml", """<testsuite tests="4">
          <testcase name="one"><error /></testcase>
          <testcase name="two"><skipped /></testcase>
          <testcase name="three" status="notrun" />
        </testsuite>""")
        data = compare_reports(a, a, before_exit=1, after_exit=1)
        self.assertEqual(data["existing_failures"], 1)
        self.assertEqual(data["after"]["errors"], 1)
        self.assertEqual(data["after"]["skipped"], 2)
        self.assertTrue(data["after"]["incomplete"])
        self.assertEqual(data["verdict"], "review")

    def test_cli_json_privacy_and_validation(self):
        a = self.write("private-sample.json", report(("private-sample", "passed")))
        self.cli(0, a, a, "--positions")
        self.cli(2, a, a, "--before-exit", 1)
        self.cli(2, a, a, "--after-exit", "private-sample")
        self.cli(2, self.root / "private-sample.missing", a)
        for payload in ["{private-sample", "<private-sample", "<unknown/>", "[]",
                        "<!DOCTYPE testsuite><testsuite/>", '{"tests":[],"tests":[]}',
                        {"tests": [None]}, {"tests": {}, "exit_code": 0},
                        {"tests": [{"name": " ", "status": "passed"}]}, {"tests": [{}]},
                        report(("case", "private-sample")), dict(self.head, exit_code=True),
                        dict(self.head, unhandled_errors="private-sample")]:
            self.cli(2, a, self.write("invalid", payload))

    def test_junit_no_false_clean_on_incomplete_or_flaky_report(self):
        test = '<testcase name="sample"/>'
        baseline = self.write("old.xml", f"<testsuite>{test}</testsuite>")
        for sample in [f'<testsuites errors="1"><testsuite>{test}</testsuite></testsuites>',
                       f'<testsuite tests="4">{test}</testsuite>',
                       f'<testsuite failures="1">{test}</testsuite>',
                       f'<testsuite>{test}<error/></testsuite>',
                       f'<testsuite status="failed">{test}</testsuite>',
                       '<testsuite><testcase name="sample"><flakyFailure/></testcase></testsuite>',
                       '<testsuite><testcase name="sample" result="failed"/></testsuite>']:
            with self.subTest(sample=sample):
                candidate = self.write("new.xml", sample)
                self.cli(1, baseline, candidate, "--before-exit", 0, "--after-exit", 0)

    def test_packaged_demo_and_cli_exit_codes(self):
        root = Path(__file__).resolve().parents[1]
        before, after = [root / "examples" / name for name in ("before.json", "after.json")]
        for a, b, expected in [(before, after, 0), (after, before, 1),
                               (before, self.root / "private-sample", 2)]:
            result = subprocess.run([sys.executable, "-B", root / "mergecraft.py", "compare", a, b],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertNotIn("private-sample", result.stderr + result.stdout)
            if expected == 0:
                body = json.loads(result.stdout)
                self.assertEqual(body["fixed"], 1)
                self.assertEqual(body["after"]["passed"], 6)
            elif expected == 1:
                self.assertEqual(json.loads(result.stdout)["new_failures"], 1)
