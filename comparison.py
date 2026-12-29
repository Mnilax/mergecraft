"""Compare local test reports without exposing names, paths, output or stack traces."""
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path


FAILED = {"failed", "error"}
SKIPPED = {"pending", "skipped", "todo", "disabled", "notrun"}


def _label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing or invalid name")
    return value


def _exit(value):
    if isinstance(value, str):
        digits = value.removeprefix("-")
        if digits.isascii() and digits.isdigit():
            value = int(value)
    if type(value) is not int or not -(2**31) <= value < 2**32:
        raise ValueError("Expected an integer exit code")
    return value


@dataclass
class _Report:
    exit_code: int | None
    rows: dict = field(default_factory=lambda: defaultdict(list))
    counts: Counter = field(default_factory=Counter)
    unhandled: Counter = field(default_factory=Counter)
    incomplete: bool = False

    def add(self, suite, name, status):
        if status in SKIPPED:
            status = "skipped"
        elif status not in {"passed", "failed", "error"}:
            raise ValueError("Unsupported test status")
        self.counts[status] += 1
        self.rows[(suite, _label(name))].append((self.counts.total(), status))

    def summary(self):
        failed = self.counts["failed"] + self.counts["error"] + self.unhandled.total()
        return {
            "tests": self.counts.total(),
            "passed": self.counts["passed"],
            "failed": self.counts["failed"],
            "errors": self.counts["error"],
            "skipped": self.counts["skipped"],
            "duplicates": self.counts.total() - len(self.rows),
            "unhandled_errors": self.unhandled.total(),
            "exit_code": self.exit_code,
            "exit_only_failure": self.exit_code not in (0, None) and not failed,
            "incomplete": self.incomplete,
        }


def _object(value):
    if not isinstance(value, dict):
        raise ValueError("Expected an object")
    return value


def _array(value):
    if not isinstance(value, list):
        raise ValueError("Expected an array")
    return value


def _json_report(data, exit_code):
    data = _object(data)
    if ("tests" in data) == ("testResults" in data):
        raise ValueError("Expected exactly one test report format")
    if "exit_code" in data:
        recorded = _exit(data["exit_code"])
        if exit_code is not None and exit_code != recorded:
            raise ValueError("Exit codes disagree")
        exit_code = recorded
    report = _Report(exit_code)
    if "tests" in data:
        for case in _array(data["tests"]):
            suite = _object(case).get("suite", "")
            if not isinstance(suite, str):
                raise ValueError("Invalid suite")
            report.add(suite, case.get("name"), case.get("status"))
    else:
        for suite in _array(data["testResults"]):
            name = _label(_object(suite).get("name"))
            assertions = _array(suite.get("assertionResults"))
            failures = 0
            for case in assertions:
                status = _object(case).get("status")
                report.add(name, case.get("fullName"), status)
                failures += status in FAILED
            status = suite.get("status")
            if (not assertions or status not in (None, "passed", "failed")
                    or (status == "failed" and not failures)):
                report.incomplete = True
        totals = {"numTotalTests": report.counts.total(), "numFailedTests": report.counts["failed"],
                  "numPassedTests": report.counts["passed"]}
        for key, actual in totals.items():
            if key in data and (type(data[key]) is not int or data[key] != actual):
                report.incomplete = True
        if data.get("numFailedTestSuites") and not (report.counts["failed"] or report.counts["error"]):
            report.incomplete = True

    if "unhandled_errors" in data and "unhandledErrors" in data:
        raise ValueError("Repeated unhandled error field")
    for error in _array(data.get("unhandled_errors", data.get("unhandledErrors", []))):
        if isinstance(error, dict):
            _label(error.get("message"))
        else:
            _label(error)
        report.unhandled[json.dumps(error, sort_keys=True)] += 1
    if "success" in data and type(data["success"]) is not bool:
        raise ValueError("Invalid success flag")
    if data.get("success") is False and not (report.counts["failed"] or report.counts["error"]
                                             or report.unhandled):
        report.incomplete = True
    return report


def _tag(node):
    return node.tag.rsplit("}", 1)[-1]


def _junit_case(case):
    tags = {_tag(child) for child in case}
    status = case.get("status", "").lower()
    result = case.get("result", "").lower()
    if "error" in tags or status == "error" or result == "error":
        return "error"
    if "failure" in tags or status == "failed" or result == "failed":
        return "failed"
    if "skipped" in tags or status in SKIPPED or result in SKIPPED or result == "suppressed":
        return "skipped"
    if status not in {"", "run", "passed", "success"} or result not in {"", "passed", "completed", "success"}:
        raise ValueError("Unsupported JUnit status")
    return "passed"


def _xml_report(text, exit_code):
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("Unsupported XML declarations")
    root = ET.fromstring(text)
    report = _Report(exit_code)

    def visit(node, path):
        if _tag(node) not in {"testsuite", "testsuites"}:
            raise ValueError("Expected JUnit XML")
        if _tag(node) == "testsuite" and node.get("name"):
            path = (*path, node.get("name"))
        if node.get("status", "").lower() not in {"", "passed", "success", "completed"}:
            report.incomplete = True
        start = report.counts.copy()
        for child in node:
            tag = _tag(child)
            if tag in {"testsuite", "testsuites"}:
                visit(child, path)
            elif tag == "testcase":
                suite = (*path, child.get("classname", ""))
                report.add(suite, child.get("name"), _junit_case(child))
                if any(_tag(v) in {"flakyFailure", "flakyError", "rerunFailure", "rerunError"}
                       for v in child):
                    report.incomplete = True
            elif tag in {"failure", "error", "skipped"}:
                report.incomplete = True
        # A runner can report suite-level failures without emitting a testcase.
        cases = report.counts - start
        totals = {"tests": cases.total(), "failures": cases["failed"], "errors": cases["error"],
                  "skipped": cases["skipped"]}
        for key, actual in totals.items():
            if key in node.attrib and int(node.get(key)) != actual:
                report.incomplete = True

    visit(root, ())
    return report


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Repeated JSON key")
        result[key] = value
    return result


def _read(source, exit_code, side):
    try:
        if exit_code is not None:
            exit_code = _exit(exit_code)
        if isinstance(source, dict):
            return _json_report(source, exit_code)
        text = Path(source).read_text(encoding="utf-8-sig")
        if text.lstrip().startswith("<"):
            return _xml_report(text, exit_code)
        return _json_report(json.loads(text, object_pairs_hook=_unique_keys), exit_code)
    except (OSError, ValueError, TypeError, RecursionError, ET.ParseError):
        raise ValueError(f"Invalid {side} report or exit code. Check the file, format and values.") from None


def compare_reports(before, after, *, before_exit=None, after_exit=None, positions=False):
    """Compare two report paths or decoded JSON objects. Return aggregate evidence."""
    base = _read(before, before_exit, "before")
    head = _read(after, after_exit, "after")
    changes = {key: 0 for key in ("new_failures", "existing_failures", "fixed", "missing",
                                 "added", "untested", "newly_skipped", "ambiguous")}
    locations = defaultdict(list)

    def record(change, old, new):
        changes[change] += 1
        if positions:
            locations[change].append({"before": [n for n, _ in old], "after": [n for n, _ in new]})

    for key in base.rows | head.rows:
        old, new = base.rows.get(key, []), head.rows.get(key, [])
        if len(old) > 1 or len(new) > 1:
            record("ambiguous", old, new)
            continue
        was = old[0][1] if old else None
        now = new[0][1] if new else None
        if not old:
            record("added", old, new)
        if not new:
            record("missing", old, new)
        if now in (None, "skipped"):
            record("untested", old, new)
            if now == "skipped" and was not in (None, "skipped"):
                record("newly_skipped", old, new)
        elif now in FAILED:
            record("existing_failures" if was in FAILED else "new_failures", old, new)
        elif was in FAILED:
            record("fixed", old, new)

    old, new = base.summary(), head.summary()
    clean = (old["tests"] and old["exit_code"] is not None and not old["exit_only_failure"]
             and not old["incomplete"] and old["tests"] > old["skipped"]
             and new["tests"] and new["exit_code"] == 0 and not new["incomplete"]
             and new["passed"] == new["tests"] and not new["unhandled_errors"]
             and not changes["missing"] and not changes["ambiguous"])
    result = {"verdict": "clean" if clean else "review", "before": old, "after": new, **changes,
              "unhandled_errors": {
                  "new": (head.unhandled - base.unhandled).total(),
                  "existing": (head.unhandled & base.unhandled).total(),
                  "cleared": (base.unhandled - head.unhandled).total(),
              }}
    if positions:
        result["positions"] = dict(locations)
    return result


def _run(args):
    try:
        result = compare_reports(args.before, args.after, before_exit=args.before_exit,
                                 after_exit=args.after_exit, positions=args.positions)
    except ValueError as error:
        print(error, file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(result, indent=2))
    if result["verdict"] != "clean":
        raise SystemExit(1)


def register(subparsers):
    parser = subparsers.add_parser("compare", help="Compare JUnit XML or JSON reports offline",
                                   description=__doc__)
    parser.add_argument("before", help="Baseline report")
    parser.add_argument("after", help="Candidate report")
    parser.add_argument("--before-exit", metavar="CODE", help="Baseline runner exit code")
    parser.add_argument("--after-exit", metavar="CODE", help="Candidate runner exit code")
    parser.add_argument("--positions", action="store_true", help="Include one-based test ordinals")
    parser.set_defaults(handler=_run)
