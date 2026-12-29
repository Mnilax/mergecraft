import datetime
import json
import subprocess
import sys
import unittest
from pathlib import Path

from scout import cohort, summarize

ROOT = Path(__file__).resolve().parents[1]
START = datetime.date(2026, 3, 1)
END = datetime.date(2026, 3, 31)


def person(uid, role="NONE"):
    return {"user": {"id": uid, "type": "User"}, "author_association": role}


def pr(number=1, **fields):
    return {**person(number), "number": number, "created_at": "2026-03-01T04:00:00Z",
            "state": "open", "merged_at": None, **fields}


def review(when, role="MEMBER", **fields):
    return {**person(40, role), "state": "APPROVED", "submitted_at": when, **fields}


class CohortTests(unittest.TestCase):
    def test_decided_denominator_and_repeated_external_authors(self):
        merged = pr(state="closed", merged_at="2026-03-01T08:00:00Z")
        rows = [[merged, pr(2, **person(1, "CONTRIBUTOR"), state="closed",
                            merged_at="2026-03-01T16:00:00Z")],
                [merged, pr(3, state="closed", closed_at="2026-03-01T10:00:00Z"), pr(4)]]
        result = cohort(rows, START, END)
        self.assertEqual(result["opened"], 4)
        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["likely_external"], 4)
        self.assertEqual(result["merged"], 2)
        self.assertEqual(result["closed_unmerged"], 1)
        self.assertEqual(result["open"], 1)
        self.assertEqual(result["decided"], 3)
        self.assertEqual(result["merged_pct_of_decided"], 66.67)
        self.assertEqual(result["median_hours_to_merge"], 8)
        self.assertEqual(result["median_hours_to_decision"], 6)
        self.assertEqual(result["distinct_likely_external_authors"], 3)
        self.assertEqual(result["distinct_merged_authors"], 1)
        self.assertEqual(result["most_merges_by_one_external_author"], 2)

    def test_utc_opening_dates_not_merge_dates(self):
        rows = [pr(1, created_at="2026-02-28T23:59:59Z"),
                pr(2, created_at="2026-03-01T01:00:00+01:00"),
                pr(3, created_at="2026-04-01T01:59:00+02:00", state="closed",
                   merged_at="2026-04-01T00:29:00Z"),
                pr(4, created_at="2026-04-01T00:00:00Z")]
        result = cohort(rows, START, END)
        self.assertEqual(result["opened"], 2)
        self.assertEqual(result["median_hours_to_merge"], 0.5)
        self.assertEqual(cohort(rows, START, START)["opened"], 1)

    def test_issue_rows_and_pull_rows_count_only_once(self):
        row = pr(7, state="closed", merged_at="2026-03-01T04:00:00Z")
        issue = dict(row, html_url="https://example.invalid/team/project/pull/7")
        del issue["number"]
        issue["pull_request"] = {"merged_at": issue.pop("merged_at")}
        result = cohort([[{"html_url": "https://example.invalid/team/project/issues/1"}, issue],
                         [row]], START, END)
        self.assertEqual(result["merged"], 1)
        self.assertEqual(result["median_hours_to_merge"], 0)
        self.assertEqual(result["duplicates"], 1)

    def test_roles_and_missing_coverage(self):
        rows = [pr(1, **person(1, "OWNER")), pr(2, **person(2, "MEMBER")),
                pr(3, **person(3, "COLLABORATOR")), pr(4, user={"type": "Bot"}),
                pr(5, user={"type": "User", "login": "automation[bot]", "id": 5}),
                pr(6, user=None), pr(7, author_association="UNKNOWN"), pr(8, user={"type": "User"}),
                pr(9, **person(9, "FIRST_TIME_CONTRIBUTOR")), pr(10, **person(10, "FIRST_TIMER"))]
        result = cohort(rows, START, END)
        self.assertEqual(result["internal"], 3)
        self.assertEqual(result["unclassified"], 3)
        self.assertEqual(result["bots"], 2)
        self.assertEqual(result["likely_external"], 2)
        self.assertEqual(result["reviews_missing"], 2)
        self.assertIsNone(result["merged_pct_of_decided"])
        self.assertIsNone(result["median_hours_to_first_maintainer_review"])
        self.assertIsNone(result["median_hours_to_merge"])
        self.assertIsNone(result["median_hours_to_decision"])

    def test_review_latency_excludes_bots_peers_pending_and_late_reviews(self):
        rows = [pr(1, reviews=[review("2026-03-01T07:00:00Z"),
                               review("2026-03-01T04:30:00Z", "CONTRIBUTOR"),
                               review("2026-03-01T04:10:00Z", user={"type": "Bot"}),
                               review("2026-03-01T06:00:00Z", "OWNER", state="COMMENTED"),
                               review("2026-03-01T04:01:00Z", state="PENDING")]),
                pr(2, reviews=[]), pr(3), pr(4, state="closed", closed_at="2026-03-01T05:00:00Z",
                                          reviews=[review("2026-03-01T05:01:00Z")])]
        result = cohort(rows, START, END)
        self.assertEqual(result["reviewed"], 1)
        self.assertEqual(result["median_hours_to_first_maintainer_review"], 2)
        self.assertEqual(result["reviews_missing"], 1)

    def test_empty_and_closed_only(self):
        self.assertEqual(cohort([], START, END)["opened"], 0)
        rows = [pr(state="closed", closed_at="2026-03-01T07:00:00Z")]
        self.assertEqual(cohort(rows, START, END)["merged_pct_of_decided"], 0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            cohort([], END, START)
        bad = [None, {}, [pr(), []], [[None]], [pr(number=True)], [pr(user=[])],
               [pr(state="draft")], [pr(state="closed")], [pr(reviews=[False])],
               [pr(created_at="2026-03-14T01:00:00")], [pr(merged_at="2026-03-01T13:00:00Z")],
               [pr(state="closed", merged_at="2026-02-28T00:00:00Z")],
               [pr(reviews=[review("2026-02-28T00:00:00Z")])], [pr(pull_request={})],
               [pr(), pr(state="closed", closed_at="2026-03-01T05:00:00Z")],
               [pr(html_url="https://example.invalid/team/project/pull/3")],
               [pr(1, html_url="https://example.invalid/team/a/pull/1"),
                pr(2, html_url="https://example.invalid/team/b/pull/2")]]
        for rows in bad:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                cohort(rows, START, END)


class ScoutCliTests(unittest.TestCase):
    def run_scout(self, *args, data=b""):
        return subprocess.run([sys.executable, "-B", ROOT / "mergecraft.py", "scout", *args,
                               "--since", "2026-03-01", "--until", "2026-03-31"],
                              input=data, capture_output=True)

    def test_output_is_aggregate_only(self):
        row = pr(42, html_url="https://example.invalid/team/project/pull/42", title="sample-private-note")
        row["user"].update(id=12345678, login="fictional-contributor")
        for args in [(), ("-",)]:
            result = self.run_scout(*args, data=b"\xef\xbb\xbf" + json.dumps([[row]]).encode())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["opened"], 1)
            for value in [b"12345678", b"sample-private-note", b"fictional-contributor", b"example.invalid"]:
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_cli_errors_do_not_echo_input_paths_or_values(self):
        for args, data in [(("sample-private-note/missing.json",), b""), ((), b"sample-private-note"),
                           ((), json.dumps([pr(created_at="sample-private-note")]).encode())]:
            result = self.run_scout(*args, data=data)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(b"sample-private-note", result.stdout + result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)

    def test_demo_file(self):
        result = self.run_scout(ROOT / "examples" / "cohort.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        expected = {"opened": 15, "likely_external": 13, "merged": 8, "closed_unmerged": 2, "open": 3,
                    "decided": 10, "merged_pct_of_decided": 80, "median_hours_to_first_maintainer_review": 7.5}
        self.assertEqual({key: report[key] for key in expected}, expected)


class ScoutTests(unittest.TestCase):
    def test_counts_only_distinct_merged_pulls(self):
        def row(n, author=1, role="NONE", kind="User"):
            return {"html_url": str(n), "pull_request": {"merged_at": "date"},
                    "author_association": role, "user": {"type": kind, "id": author}}

        result = summarize([[row(1), row(2), row(3, role="MEMBER"), row(4, kind="Bot")],
                            [row(1), row(5, 2, "CONTRIBUTOR"), {}, dict(row(6), pull_request={})]])
        self.assertEqual(list(result.values()), [5, 3, 2, 2])

    def test_empty(self):
        self.assertFalse(any(summarize([]).values()))

    def test_merge_date(self):
        rows = [{"html_url": day, "pull_request": {"merged_at": day + "T00:00:00Z"}}
                for day in ("2025-12-31", "2026-01-01")]
        self.assertEqual(summarize([rows], datetime.date(2026, 1, 1))["merged_in_sample"], 1)
