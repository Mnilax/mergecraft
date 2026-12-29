import json
import unittest

from deskdata import normalize


def pr(number=14578, repo="sample/compiler", **fields):
    row = {"number": number, "state": "OPEN", "headRefOid": "a" * 40,
           "updatedAt": "2026-03-01T04:00:00Z", "title": "Handle empty arguments"}
    if repo:
        row["url"] = f"https://github.com/{repo}/pull/{number}"
    return {**row, **fields}


def check(conclusion):
    return {"status": "COMPLETED", "conclusion": conclusion}


class QueueTests(unittest.TestCase):
    def test_masking_and_details_allowlist(self):
        source = pr(author={"login": "private-sample"}, body="private-sample",
                    comments=["private-sample"], statusCheckRollup=[
                        {**check("success"), "name": "private-sample", "detailsUrl": "private-sample"}])
        before = json.dumps(source)
        masked = normalize([source])[0]
        self.assertEqual((masked["project"], masked["label"], masked["title"]),
                         ("Project 01", "PR 01", ""))
        detail = normalize([source], details=True)[0]
        self.assertEqual((detail["project"], detail["label"], detail["title"]),
                         ("sample/compiler", "#14578", "Handle empty arguments"))
        for value in (source["url"], source["headRefOid"], source["updatedAt"], "private-sample"):
            self.assertNotIn(value, json.dumps([masked, detail]))
        for value in ("14578", "Handle empty arguments", "sample/compiler"):
            self.assertNotIn(value, json.dumps(masked))
        self.assertEqual(before, json.dumps(source))

    def test_empty_snapshot_and_missing_url(self):
        self.assertEqual(normalize([]), [])
        self.assertEqual(normalize([[]], [pr()]), [])
        self.assertFalse(normalize([pr(repo=None)])[0]["changed"])
        self.assertTrue(normalize([pr(repo=None)], [])[0]["changed"])
        self.assertEqual(normalize([pr(repo=None)], details=True)[0]["project"], "Project 01")

    def test_duplicate_pages_and_project_identity(self):
        a = pr(801)
        b = pr(801, "sample/other")
        c = pr(802)
        result = normalize([[a, b], [c, a]], [c, pr(801, "Sample/Compiler")])
        self.assertEqual([r["project"] for r in result], ["Project 01", "Project 02", "Project 01"])
        self.assertEqual([r["label"] for r in result], ["PR 01", "PR 02", "PR 03"])
        self.assertEqual([r["changed"] for r in result], [False, True, False])
        with self.assertRaises(ValueError):
            normalize([a, dict(a, state="MERGED")])
        with self.assertRaises(ValueError):
            normalize([a], [pr(repo=None)])

    def test_checks_runs_and_approval_waits(self):
        row = pr(statusCheckRollup=[check("SUCCESS"), check("SKIPPED"), {"state": "SUCCESS"}],
                 workflowRuns=[check("action_required"), check("success")])
        out = normalize([row])[0]
        self.assertEqual((out["category"], out["ci"], out["passed"], out["skipped"]),
                         ("waiting", "Approval", 2, 1))
        self.assertEqual(out["pending"], 0)
        out = normalize([pr(workflowRuns=[check("action_required")])])[0]
        self.assertEqual((out["ci"], out["passed"], out["failed"], out["pending"]),
                         ("Approval", 0, 0, 0))

    def test_no_inferred_success(self):
        for checks, expected in ((None, "Unknown"), ([], "Unknown"),
                                 ([check("neutral"), check("skipped")], "Skipped"),
                                 ([check("SUCCESS"), check("future_state")], "Unknown"),
                                 ([{"state": "pending"}, check("SUCCESS")], "Running"),
                                 ([{"status": "in_progress", "conclusion": ""}], "Running"),
                                 ([{"status": "COMPLETED"}], "Unknown")):
            row = normalize([pr(statusCheckRollup=checks)])[0]
            self.assertEqual(row["ci"], expected)
            self.assertEqual(row["category"], "waiting")
            self.assertNotEqual(row["review"], "Approved")

    def test_failed_or_interrupted_runs_need_attention(self):
        for value in ("failure", "startup_failure", "timed_out", "cancelled", "stale"):
            row = normalize([pr(workflowRuns=[check(value)], reviewDecision="APPROVED")])[0]
            self.assertEqual((row["ci"], row["category"], row["failed"]), ("Failed", "action", 0))
        row = normalize([pr(statusCheckRollup=[check("SUCCESS"), {"state": "ERROR"},
                                                {"status": "QUEUED"}])])[0]
        self.assertEqual((row["ci"], row["passed"], row["failed"], row["pending"]),
                         ("Failed", 1, 1, 1))

    def test_no_jobs_started_is_distinct_from_failed_checks(self):
        startup = dict(check("failure"), job_count=0)
        for run in (startup, check("startup_failure")):
            row = normalize([pr(workflowRuns=[run])])[0]
            self.assertEqual((row["category"], row["ci"], row["reason"]),
                             ("action", "Failed", "Startup failure"))
            self.assertIn("workflow startup", row["next"])
        for item in (pr(workflowRuns=[check("failure")]),
                     pr(workflowRuns=[startup, dict(check("failure"), job_count=1)]),
                     pr(workflowRuns=[startup], statusCheckRollup=[check("FAILURE")])):
            self.assertEqual(normalize([item])[0]["reason"], "Check failed")
        gated = pr(workflowRuns=[dict(check("action_required"), job_count=0)])
        self.assertEqual(normalize([gated])[0]["ci"], "Approval")
        for item in (dict(startup, job_count=False), dict(check("success"), job_count=-1)):
            with self.assertRaises(ValueError):
                normalize([pr(workflowRuns=[item])])

    def test_startup_message_is_scoped_to_failed_workflows(self):
        broken = dict(check("failure"), job_count=0)
        done = dict(check("success"), job_count=6)
        out = normalize([pr(workflowRuns=[broken, done], statusCheckRollup=[check("SUCCESS")])])[0]
        self.assertEqual(out["reason"], "Startup failure")
        self.assertIn("failed runs", out["next"])
        self.assertEqual(out["passed"], 1)

    def test_secondary_blocker_survives_priority_and_is_compared(self):
        base = pr(statusCheckRollup=[check("failure")])
        for flag, text in (({"blocked": True}, "Explicit blocker"), ({"isDraft": True}, "Draft"),
                           ({"mergeStateStatus": "BEHIND"}, "Behind base")):
            now = dict(base, **flag)
            item = normalize([now], [base])[0]
            self.assertEqual(item["reason"], "Check failed")
            self.assertIn(text, item["flags"])
            self.assertIn(text, item["changes"])
            self.assertIn(text + " cleared", normalize([base], [now])[0]["changes"])

    def test_review_states_and_conflicts(self):
        for fields, reason in (({"mergeable": "CONFLICTING"}, "Merge conflict"),
                               ({"mergeStateStatus": "DIRTY"}, "Merge conflict"),
                               ({"isDraft": True}, "Draft"), ({"blocked": True}, "Blocked"),
                               ({"unresolved": 1}, "Open threads"),
                               ({"reviewDecision": "CHANGES_REQUESTED"}, "Changes requested")):
            row = normalize([pr(**fields)])[0]
            self.assertEqual((row["category"], row["reason"]), ("action", reason))
        for decision in ("APPROVED", "REVIEW_REQUIRED", None):
            row = normalize([pr(reviewDecision=decision, statusCheckRollup=[check("success")])])[0]
            self.assertEqual(row["category"], "waiting")
            self.assertEqual(row["review"] == "Approved", decision == "APPROVED")
        row = normalize([pr(mergeStateStatus="BLOCKED", reviewDecision="APPROVED")])[0]
        self.assertEqual(row["reason"], "Merge blocked")

    def test_ignore_signals_from_other_revisions(self):
        row = pr(reviewDecision="APPROVED", reviewHeadOid="b" * 40,
                 workflowRuns=[{**check("failure"), "head_sha": "b" * 40},
                               {**check("success"), "head_sha": "a" * 40}])
        result = normalize([row])[0]
        self.assertEqual((result["review"], result["ci"]), ("Outdated", "Passed"))
        result = normalize([dict(row, headRefOid=None)])[0]
        self.assertEqual((result["review"], result["ci"]), ("Outdated", "Unknown"))

    def test_terminal_state_takes_priority(self):
        for state in ("MERGED", "CLOSED"):
            row = pr(state=state, unresolved=1, reviewDecision="CHANGES_REQUESTED",
                     statusCheckRollup=[check("FAILURE")])
            result = normalize([row], [pr()])[0]
            self.assertEqual(result["category"], state.lower())
            self.assertIn(state.title(), result["changes"])
            self.assertFalse(normalize([row], [row])[0]["changed"])

    def test_deltas_use_semantic_changes(self):
        base = pr(statusCheckRollup=[check("success"), check("skipped")])
        for changes in ({"headRefOid": "b" * 40}, {"updatedAt": "2026-03-02T00:00:00Z"},
                        {"reviewDecision": "APPROVED"}, {"unresolved": 2},
                        {"statusCheckRollup": [check("success")]}):
            row = normalize([dict(base, **changes)], [base])[0]
            self.assertTrue(row["changed"])
            self.assertTrue(row["changes"])
        same = dict(base, statusCheckRollup=base["statusCheckRollup"][::-1],
                    updatedAt="2026-03-01T06:00:00+02:00")
        self.assertFalse(normalize([same], [base])[0]["changed"])

    def test_reject_ambiguous_and_invalid_input_without_echo(self):
        for data in ({}, "private-sample", [[], pr()], [pr(), []], [None],
                     [pr(url="https://github.com/sample/compiler/pull/42")],
                     [pr(url="https://github.com/sample/compiler/pull/14578?private-sample")],
                     [pr(url="https://{user}@github.com/sample/compiler/pull/14578".format(user="private-sample"))],
                     [pr(statusCheckRollup=[None])], [pr(workflowRuns={})],
                     [pr(number=True)], [pr(unresolved=-1)], [pr(mergeable=[])],
                     [pr(isDraft="false")], [pr(blocked=1)], [pr(title=1)],
                     [pr(headRefOid="private-sample")], [pr(state="private-sample")],
                     [pr(updatedAt="private-sample")], [pr(updatedAt="2026-03-04T10:00:00")]):
            with self.assertRaises(ValueError) as error:
                normalize(data)
            self.assertNotIn("private-sample", str(error.exception))
        with self.assertRaises(ValueError):
            normalize([pr()], details="false")
