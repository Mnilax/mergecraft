import datetime
import unittest

from scout import summarize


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
