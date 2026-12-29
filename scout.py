"""Summarize GitHub exports locally. No network or user identifiers in output."""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from statistics import median

EXTERNAL = {"NONE", "CONTRIBUTOR", "FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR"}
INTERNAL = {"OWNER", "MEMBER", "COLLABORATOR"}


def summarize(pages, since=None):
    seen = set()
    authors = Counter()
    for page in pages:
        for item in page:
            user = item.get("user") or {}
            key = item.get("html_url")
            if not key or key in seen or not item.get("pull_request", {}).get("merged_at"):
                continue
            if since and date.fromisoformat(item["pull_request"]["merged_at"][:10]) < since:
                continue
            seen.add(key)
            if (item.get("author_association") in EXTERNAL and user.get("type") == "User"
                    and user.get("id") and not user.get("login", "").endswith("[bot]")):
                authors[user["id"]] += 1
    return {"merged_in_sample": len(seen), "likely_external_merges": sum(authors.values()),
            "distinct_likely_external_authors": len(authors),
            "most_merges_by_one_external_author": max(authors.values(), default=0)}


def _date(value):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return day
    except ValueError:
        pass
    raise ValueError("Use YYYY-MM-DD for both UTC dates.")


def _timestamp(value):
    if isinstance(value, str) and "T" in value:
        try:
            stamp = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
            if stamp.tzinfo:
                return stamp.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            pass
    raise ValueError("Expected an ISO timestamp with a time zone.")


def _rows(data):
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of records or pages.")
    pages = data if data and isinstance(data[0], list) else [data]
    for page in pages:
        if not isinstance(page, list):
            raise ValueError("Expected an array of pages.")
        for item in page:
            if not isinstance(item, dict):
                raise ValueError("Expected a JSON object in each row.")
            yield item


def _author(row):
    user = row.get("user")
    if user is None:
        return "unclassified", None
    if not isinstance(user, dict):
        raise ValueError("Expected a user object or null.")
    login = user.get("login") or ""
    if not isinstance(login, str):
        raise ValueError("Expected a string login.")
    if user.get("type") == "Bot" or login.lower().endswith("[bot]"):
        return "bots", None
    role = row.get("author_association")
    uid = user.get("id")
    if user.get("type") == "User" and isinstance(role, str) and type(uid) is int and uid > 0:
        if role in EXTERNAL:
            return "likely_external", uid
        if role in INTERNAL:
            return "internal", uid
    return "unclassified", None


def _first_review(reviews, opened, decided):
    times = []
    for review in _rows(reviews):
        if review.get("state") in ("PENDING", "pending") or review.get("submitted_at") is None:
            continue
        if _author(review)[0] == "internal":
            submitted = _timestamp(review["submitted_at"])
            if submitted < opened:
                raise ValueError("A review predates the pull request.")
            if decided is None or submitted <= decided:
                times.append(submitted)
    return min(times, default=None)


def _identity(row):
    # GitHub's issues and pulls endpoints can describe the same PR.
    url = row.get("html_url")
    match = re.fullmatch(r"https?://([^/]+/[^/]+/[^/]+)/pull/(\d+)/?", url) if isinstance(url, str) else None
    if match and len(match[2]) > 20:
        raise ValueError("Invalid pull request number.")
    number = row.get("number", int(match[2]) if match else None)
    if type(number) is not int or number < 1 or (match and int(match[2]) != number):
        raise ValueError("Expected a consistent positive pull request number.")
    return number, match[1].lower() if match else None


def _outcome(row, opened):
    pull = row.get("pull_request", row)
    if not isinstance(pull, dict) or "merged_at" not in pull:
        raise ValueError("Include merged_at in each PR, using null when unmerged.")
    state = row.get("state")
    if state not in ("open", "closed"):
        raise ValueError("Expected state open or closed.")
    merged = pull["merged_at"]
    closed = row.get("closed_at")
    if state == "open":
        if merged is not None or closed is not None:
            raise ValueError("An open PR cannot have a merge or close time.")
        return "open", None
    decision = _timestamp(merged if merged is not None else closed)
    if decision < opened:
        raise ValueError("A decision predates the pull request.")
    return ("merged" if merged is not None else "closed_unmerged"), decision


def _hours(samples):
    return round(median(samples) / 3600, 2) if samples else None


def cohort(records, since, until):
    """Measure outcomes at export time for PRs opened in an inclusive UTC window."""
    if since > until:
        raise ValueError("The start date must be on or before the end date.")
    seen = {}
    repositories = set()
    counts, authors, merged_authors = Counter(), set(), Counter()
    decisions, merges, reviews = [], [], []
    for row in _rows(records):
        if "pull_request" not in row and "merged_at" not in row:
            url = row.get("html_url", "")
            if isinstance(url, str) and ("/issues/" in url or ("repository_url" in row and not url)):
                continue  # Non-PR issue in an issues export.
            raise ValueError("Expected a GitHub issues or pulls export.")
        number, repo = _identity(row)
        if repo:
            repositories.add(repo)
            if len(repositories) > 1:
                raise ValueError("Use a separate export for each repository.")
        opened = _timestamp(row.get("created_at"))
        if not since <= opened.date() <= until:
            continue
        group, author = _author(row)
        outcome, decided = _outcome(row, opened)
        supplied = row.get("reviews") is not None
        first = _first_review(row["reviews"], opened, decided) if supplied else None
        snapshot = opened, group, author, outcome, decided, supplied, first
        if number in seen:
            if seen[number] != snapshot:
                raise ValueError("Conflicting records for a PR. Export one consistent snapshot.")
            counts["duplicates"] += 1
            continue
        seen[number] = snapshot
        counts[group] += 1
        if group != "likely_external":
            continue
        authors.add(author)
        counts[outcome] += 1
        if decided:
            elapsed = (decided - opened).total_seconds()
            decisions.append(elapsed)
            if outcome == "merged":
                merged_authors[author] += 1
                merges.append(elapsed)
        if not supplied:
            counts["reviews_missing"] += 1
        if first:
            reviews.append((first - opened).total_seconds())

    return {
        "since": since.isoformat(), "until": until.isoformat(),
        "opened": len(seen), "duplicates": counts["duplicates"],
        "internal": counts["internal"], "bots": counts["bots"],
        "unclassified": counts["unclassified"], "likely_external": counts["likely_external"],
        "merged": len(merges), "closed_unmerged": counts["closed_unmerged"], "open": counts["open"],
        "decided": len(decisions),
        "merged_pct_of_decided": round(100 * len(merges) / len(decisions), 2) if decisions else None,
        "distinct_likely_external_authors": len(authors), "distinct_merged_authors": len(merged_authors),
        "most_merges_by_one_external_author": max(merged_authors.values(), default=0),
        "median_hours_to_merge": _hours(merges), "median_hours_to_decision": _hours(decisions),
        "reviews_missing": counts["reviews_missing"], "reviewed": len(reviews),
        "median_hours_to_first_maintainer_review": _hours(reviews),
    }


def _run(args):
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        records = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        raise ValueError("Could not read the GitHub JSON export.") from None
    print(json.dumps(cohort(records, _date(args.since), _date(args.until)), indent=2))


def register(subparsers):
    parser = subparsers.add_parser("scout", help="Measure outcomes for PRs opened in a UTC date range")
    parser.add_argument("file", nargs="?", default="-", help="GitHub issues or pulls JSON, default stdin")
    parser.add_argument("--since", required=True, metavar="YYYY-MM-DD", help="First opening date, inclusive")
    parser.add_argument("--until", required=True, metavar="YYYY-MM-DD", help="Last opening date, inclusive")
    parser.set_defaults(handler=_run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since")
    args = parser.parse_args()
    try:
        pages = json.load(sys.stdin)
        if not isinstance(pages, list) or not all(isinstance(p, list) for p in pages):
            raise ValueError("Expected an array of pages. Use gh api --paginate --slurp.")
        print(json.dumps(summarize(pages, _date(args.since) if args.since else None), indent=2))
    except (ValueError, AttributeError, TypeError):
        sys.exit("Expected GitHub issues pages and an optional YYYY-MM-DD merge date.")
