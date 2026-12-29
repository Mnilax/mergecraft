"""Turn GitHub CLI snapshots into a minimal, offline PR queue."""
import re
from collections import Counter
from datetime import datetime, timezone


_PULL = re.compile(r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+)/pull/([1-9][0-9]{0,18})/?")
_REVIEW = {"APPROVED": "Approved", "CHANGES_REQUESTED": "Changes requested",
           "REVIEW_REQUIRED": "Required", "": "Unknown"}


def _enum(row, key):
    value = row.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Expected a text status.")
    return value.upper()


def _sha(value):
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{7,64}", value):
        raise ValueError("Expected a hexadecimal revision.")
    return value.lower()


def _stamp(value):
    if value is None:
        return None
    if isinstance(value, str) and "T" in value:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo:
                return dt.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            pass
    raise ValueError("Expected an update timestamp with a time zone.")


def _identity(row):
    number, url = row.get("number"), row.get("url")
    if type(number) is not int or not 1 <= number <= 2**63 - 1:
        raise ValueError("Each pull request needs a positive integer number.")
    if url is None:
        return "", number
    match = _PULL.fullmatch(url) if isinstance(url, str) else None
    if not match or int(match[2]) != number or match[1].split("/")[1] in (".", ".."):
        raise ValueError("Use a canonical GitHub pull request URL matching the number.")
    return match[1], number


def _bucket(item):
    # CheckRun, StatusContext and Actions workflow run fields differ.
    result = _enum(item, "conclusion") or _enum(item, "state") or _enum(item, "status")
    if result in ("ACTION_REQUIRED", "WAITING"):
        return "Approval"
    if result in ("FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE", "CANCELLED", "STALE"):
        return "Failed"
    if result in ("IN_PROGRESS", "QUEUED", "PENDING", "REQUESTED", "EXPECTED"):
        return "Running"
    if result == "SUCCESS":
        return "Passed"
    if result in ("NEUTRAL", "SKIPPED"):
        return "Skipped"
    return "Unknown"


def _signals(row, key, head):
    items = row.get(key)
    if items is None:
        return []
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("Expected an array of checks or workflow runs.")
    return [item for item in items if _sha(item.get("head_sha")) in (None, head)]


def _startup_failure(item):
    count = item.get("job_count")
    if count is not None and (type(count) is not int or count < 0):
        raise ValueError("Expected a nonnegative workflow job count.")
    if count is not None:
        return count == 0
    return _enum(item, "conclusion") == "STARTUP_FAILURE"


def _classify(state, merge_state, mergeable, blocked, draft, review, unresolved, ci, startup):
    if state == "MERGED":
        return "merged", "Merged", "Verify the release tag separately if you track releases."
    if state == "CLOSED":
        return "closed", "Closed", "Check the timeline for a reason or a replacement."
    if mergeable == "CONFLICTING" or merge_state == "DIRTY":
        return "action", "Merge conflict", "Refresh the base, resolve conflicts and rerun affected tests."
    if review == "Changes requested":
        return "action", review, "Reproduce the review finding on the current revision."
    if startup:
        return "action", "Startup failure", "The failed runs started no jobs. Inspect workflow startup before treating this as a test failure."
    if ci == "Failed":
        return "action", "Check failed", "Inspect the first failing or interrupted run and compare with the base."
    if unresolved:
        return "action", "Open threads", "Check unresolved discussions against the latest patch."
    if draft or merge_state == "DRAFT":
        return "action", "Draft", "Finish the evidence before requesting review."
    if blocked:
        return "action", "Blocked", "Read the blocker and confirm who can clear it."
    if ci == "Approval":
        return "waiting", "CI approval", "Check who can authorize the run on this revision."
    if ci == "Running":
        return "waiting", "Checks running", "Wait for pending checks before drawing conclusions."
    if merge_state == "BEHIND":
        return "action", "Behind base", "Check whether the project requires a branch update."
    if review == "Outdated":
        return "waiting", "Outdated review", "Confirm that the latest revision has been reviewed."
    if review == "Required":
        return "waiting", "Review required", "Wait for an eligible reviewer to approve the patch."
    if merge_state == "BLOCKED":
        return "waiting", "Merge blocked", "Check repository rules for outstanding requirements."
    if ci in ("Unknown", "Skipped"):
        return "waiting", "Check CI", "Verify which workflows ran on the latest revision."
    if review == "Approved":
        return "waiting", "Approved", "Wait for the maintainer to merge the patch."
    return "waiting", "Awaiting review", "Check the review queue before following up."


def _read(row):
    state = _enum(row, "state")
    if state not in ("OPEN", "MERGED", "CLOSED"):
        raise ValueError("Each pull request needs an open, closed or merged state.")
    draft, blocked = row.get("isDraft", False), row.get("blocked", False)
    if type(draft) is not bool or type(blocked) is not bool:
        raise ValueError("Draft and blocked flags must be booleans.")
    unresolved = row.get("unresolved")
    if unresolved is not None and (type(unresolved) is not int or not 0 <= unresolved <= 2**31 - 1):
        raise ValueError("Expected a nonnegative unresolved thread count.")
    head, reviewed = _sha(row.get("headRefOid")), _sha(row.get("reviewHeadOid"))
    review = _REVIEW.get(_enum(row, "reviewDecision"), "Unknown")
    if reviewed and reviewed != head:
        review = "Outdated"
    checks = Counter(map(_bucket, _signals(row, "statusCheckRollup", head)))
    # A run can contain several check contexts. Use its outcome without counting it twice.
    runs = _signals(row, "workflowRuns", head)
    signals = checks + Counter(map(_bucket, runs))
    # Missing job counts are not evidence of a startup failure.
    failed_runs = []
    for run in runs:
        no_jobs = _startup_failure(run)
        if _bucket(run) == "Failed":
            failed_runs.append(no_jobs)
    startup = not checks["Failed"] and bool(failed_runs) and all(failed_runs)
    ci = next((s for s in ("Failed", "Approval", "Running", "Unknown", "Passed", "Skipped")
               if signals[s]), "Unknown")
    merge_state, mergeable = _enum(row, "mergeStateStatus"), _enum(row, "mergeable")
    category, reason, action = _classify(state, merge_state, mergeable, blocked, draft,
                                         review, unresolved, ci, startup)
    title = row.get("title", "")
    if not isinstance(title, str):
        raise ValueError("Expected a text title.")
    flags = [name for name, enabled in (
        ("Explicit blocker", blocked), ("Draft", draft or merge_state == "DRAFT"),
        ("Behind base", merge_state == "BEHIND"), ("Merge blocked", merge_state == "BLOCKED"),
        ("Merge conflict", mergeable == "CONFLICTING" or merge_state == "DIRTY"),
        ("Startup failure", startup)) if enabled and state == "OPEN"]
    result = {"category": category, "reason": reason, "next": action, "review": review, "flags": flags,
              "ci": ci, "unresolved": unresolved, "passed": checks["Passed"],
              "failed": checks["Failed"], "skipped": checks["Skipped"],
              "pending": checks["Running"] + checks["Approval"]}
    return result, head, _stamp(row.get("updatedAt"))


def _snapshot(data):
    if not isinstance(data, list):
        raise ValueError("Expected a list of pull requests or pages.")
    pages = data if data and isinstance(data[0], list) else [data]
    snapshot = {}
    for page in pages:
        if not isinstance(page, list):
            raise ValueError("Expected a list of pages.")
        for row in page:
            if not isinstance(row, dict):
                raise ValueError("Expected a pull request object.")
            project, number = _identity(row)
            key = project.lower(), number
            item = _read(row), project, row.get("title", "")
            if key in snapshot and snapshot[key] != item:
                raise ValueError("Conflicting snapshots for one pull request.")
            snapshot[key] = item
    return snapshot


def _changes(current, old):
    if old is None:
        return ["New in snapshot"]
    row, head, stamp = current
    other, old_head, old_stamp = old
    changes = []
    if head != old_head:
        changes.append("Revision changed")
    if row["reason"] != other["reason"]:
        changes.append(row["reason"])
    for flag in row["flags"]:
        if flag not in other["flags"] and flag not in changes:
            changes.append(flag)
    if row["category"] in ("action", "waiting"):
        for flag in other["flags"]:
            if flag not in row["flags"]:
                changes.append(flag + " cleared")
    if row["review"] != other["review"] and row["review"] != row["reason"]:
        changes.append("Review changed")
    if row["unresolved"] != other["unresolved"]:
        changes.append("Threads changed")
    if any(row[k] != other[k] for k in ("ci", "passed", "failed", "skipped", "pending")):
        changes.append("Checks changed")
    if not changes and stamp != old_stamp:
        changes.append("Activity updated")
    return changes


def normalize(current, previous=None, *, details=False):
    """Keep current PRs in input order. A missing prior PR never implies a merge."""
    if type(details) is not bool:
        raise ValueError("Expected a boolean display mode.")
    snapshot = _snapshot(current)
    history = {} if previous is None else _snapshot(previous)
    projects = {p for p, _ in snapshot.keys() | history.keys()}
    if "" in projects and len(projects) > 1:
        raise ValueError("Supply URLs for every row or omit them for a single project.")
    aliases = {}
    output = []
    for index, (key, (item, project, title)) in enumerate(snapshot.items(), 1):
        alias = aliases.setdefault(key[0], f"Project {len(aliases) + 1:02}")
        old = history[key][0] if key in history else None
        changes = [] if previous is None else _changes(item, old)
        output.append({**item[0], "project": project if details and project else alias,
                       "label": f"#{key[1]}" if details else f"PR {index:02}",
                       "title": title if details else "", "changed": bool(changes),
                       "changes": changes})
    return output
