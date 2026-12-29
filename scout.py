"""Summarize GitHub issues API pages locally. No network or user identifiers in output."""
import argparse
import datetime
import json
import sys
from collections import Counter


def summarize(pages, since=None):
    seen = set()
    authors = Counter()
    external = {"NONE", "CONTRIBUTOR", "FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR"}
    for page in pages:
        for item in page:
            user = item.get("user") or {}
            key = item.get("html_url")
            if not key or key in seen or not item.get("pull_request", {}).get("merged_at"):
                continue
            if since and datetime.date.fromisoformat(item["pull_request"]["merged_at"][:10]) < since:
                continue
            seen.add(key)
            if (item.get("author_association") in external and user.get("type") == "User"
                    and user.get("id") and not user.get("login", "").endswith("[bot]")):
                authors[user["id"]] += 1
    return {"merged_in_sample": len(seen), "likely_external_merges": sum(authors.values()),
            "distinct_likely_external_authors": len(authors),
            "most_merges_by_one_external_author": max(authors.values(), default=0)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", type=datetime.date.fromisoformat)
    args = parser.parse_args()
    try:
        pages = json.load(sys.stdin)
        if not isinstance(pages, list) or not all(isinstance(p, list) for p in pages):
            raise ValueError("Expected an array of pages. Use gh api --paginate --slurp.")
        print(json.dumps(summarize(pages, args.since), indent=2))
    except (ValueError, AttributeError) as error:
        sys.exit(str(error))
