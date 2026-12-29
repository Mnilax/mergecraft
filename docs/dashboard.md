# PR Dashboard

Use the dashboard to decide what to do next across projects. It reads saved files and writes a single HTML snapshot. Open it in a modern browser with JavaScript enabled, even when your machine is offline.

## One-minute tour

```sh
python mergecraft.py dashboard --demo -o ../demo.local.html
```

1. Open the file. The twelve PRs in this example are fictional.
2. Select **Changes only**. Five entries are new or changed. Select **Needs action** to narrow that to two.
3. Open a row to see what changed, review status, counts of check contexts and the next step. A green check can coexist with a request for changes.
4. Use **Clear filters** to start over. Press `/` to search, `Enter` to inspect a focused row, and `Esc` to dismiss it. The sun and moon switch themes.

The panel counts refer to the full input. Search, project, category and change filters intersect. The footer counts the visible matches. The chart and test comparison use independent inputs and stay fixed when the queue is filtered. Without either input, the sidebar groups open PRs by CI status.

## Use your own snapshots

From the checkout, replace `OWNER/PROJECT` with one repository. These optional commands use an existing GitHub CLI session. Only `gh` contacts GitHub. Include merged and closed PRs so you can see what happened to earlier work.

```sh
gh pr list -R OWNER/PROJECT --author "@me" --state all --limit 100 --json number,url,state,headRefOid,mergeable,mergeStateStatus,reviewDecision,isDraft,statusCheckRollup,updatedAt > ../day-one.local.json
python mergecraft.py dashboard ../day-one.local.json -o ../day-one.local.html
```

Repeat the export later with another filename. Use the same repository scope, filters and limit. Keep the two JSON files outside your working tree. JSON encoded as UTF-8 or UTF-16 with a byte order mark works.

```sh
python mergecraft.py dashboard ../day-two.local.json --previous ../day-one.local.json -o ../updates.local.html
```

You can pipe a single snapshot directly to `python mergecraft.py dashboard -`. Real reports are masked by default. For local identification, add `title` to the export fields and pass `--details` when generating a new report. Then open a row and follow **Open on GitHub** to inspect the live conversation. A direct link requires a canonical GitHub URL. The report never refreshes itself.

**Privacy.** The default report omits actual titles, PR numbers, repository names, authors, URLs, timestamps, revisions, logs and comments. It still shows counts, outcomes, status changes and which rows belong to the same project. Aliases follow the order of the current input and can change between reports. Use the original export to identify a row by position after deduplication. Details mode includes the project, number and full title, which could contain private information. Keep both modes local. Review any screenshot before sharing. The generator refuses to replace an existing file.

## Combine all three tools

```sh
python mergecraft.py dashboard examples/queue.json --previous examples/previous.json --cohort examples/cohort.json --since 2026-03-01 --until 2026-03-31 --compare examples/before.json examples/after.json -o ../combined.local.html
```

An opening window is required for [Repository Scout](scout.md). The bar shows the merge share of decisions, excluding open PRs. [Test Comparison](compare.md) accepts JUnit XML and JSON. Supply `--before-exit` and `--after-exit` if the reports omit process results. Use the standalone `compare` command for a machine-readable verdict. Dashboard exit status indicates whether the **file** was generated, even if a report needs review.

## Snapshot format

Use an array of PRs or an array of pages. To combine several projects, put their exported arrays inside one outer array. Use canonical `https://github.com/OWNER/PROJECT/pull/NUMBER` URLs for every PR on both sides. A single repository can omit URLs on both sides. Include a positive integer `number` and one of `OPEN`, `CLOSED` or `MERGED` in `state`. See [current](../examples/queue.json) and [previous](../examples/previous.json) examples.

```json
[
  {
    "number": 7,
    "state": "OPEN",
    "reviewDecision": "REVIEW_REQUIRED",
    "workflowRuns": [{"status": "completed", "conclusion": "action_required", "job_count": 0}]
  }
]
```

GitHub CLI supplies `statusCheckRollup` as an array of check runs and status contexts. For a more complete picture, a caller can enrich each PR with these optional fields before saving the snapshot.

| Field | Supply | Meaning |
|---|---|---|
| `workflowRuns` | Latest run per workflow on the PR head, with `status`, `conclusion` and optionally `head_sha`, `job_count` | Approval gates and startup failures can be invisible in check contexts. Runs do not add to the check totals. |
| `reviewHeadOid` | Commit ID of the review decision | A mismatch with `headRefOid` marks the review outdated. Use the same ID length. |
| `unresolved` | Count of current unresolved threads | Supply zero only after checking discussions. Missing means unknown. |
| `blocked` | Boolean | An explicit project-specific blocker, such as a paused maintainer workflow. |

**Reading CI.** Inspect the runs for the exact revision. An approval gate may have zero jobs. A startup failure requires evidence that the failed runs launched no jobs or were reported as startup failures. A neutral context is grouped with skipped checks. Unknown or absent checks cannot prove success. Old runs with mismatched head IDs are ignored.

**Reading changes.** The queue shows current PRs only. It compares head, review, checks, thread count, priority flags and update time. An updated timestamp alone means activity, which can include a bot comment. A missing row can simply reflect the export limit. The dashboard never infers a merge from a disappearance. A closed PR integrated through another branch still appears as closed unless GitHub reports a merge.

[Back to Mergecraft](../README.md)
