# Repository Scout

Find projects where different outside contributors get work reviewed and merged. Compare pull requests **opened in the same window**, then count their outcomes at export time. Run one repository at a time.

## Try it offline

From the Mergecraft checkout, run the synthetic example with Python 3.10 or later.

```sh
python mergecraft.py scout examples/cohort.json --since 2026-03-01 --until 2026-03-31
```

The [sample](../examples/cohort.json) has 15 PRs. Excluding one team member and one bot leaves 13 outside submissions from six authors. Eight merged, two closed without a merge and three remain open. The ten decisions give an 80% merge share. The median first review took 7.5 hours.

Both dates are inclusive in UTC. A PR opened in March and merged in April counts as merged in the March cohort. A February PR merged in March falls outside it. Run the same cohort against a later export to see how many pending PRs received a decision.

## Use a repository export

The optional command below uses an existing GitHub CLI session. Replace `OWNER/PROJECT` and the dates. Only `gh` contacts GitHub. Scout reads the response from standard input without saving the raw pages.

```sh
gh api --paginate --slurp "repos/OWNER/PROJECT/issues?state=all&since=2026-03-01T00:00:00Z&per_page=100" | python mergecraft.py scout - --since 2026-03-01 --until 2026-03-31
```

The issues endpoint filters by **last update**. Set its lower bound to the start of the cohort or earlier. Scout filters again by creation time and ignores ordinary issues. For a full pull request history, use the pulls endpoint instead. This can require many requests.

```sh
gh api --paginate --slurp "repos/OWNER/PROJECT/pulls?state=all&per_page=100" | python mergecraft.py scout --since 2026-03-01 --until 2026-03-31
```

Check that the export completed and includes all pages and states. A closed-only export hides the backlog. A merge-only export cannot measure the share of decisions that resulted in a merge. The separate `python scout.py --since YYYY-MM-DD` entry point retains its original merge-date summary for paged issues exports.

## Read the numbers

| Metric | Interpretation |
|---|---|
| `opened` | Unique PRs opened during the window, including internal and automated work. `duplicates` counts repeated in-window records. |
| `likely_external` | Humans with GitHub association `NONE`, `CONTRIBUTOR`, `FIRST_TIMER` or `FIRST_TIME_CONTRIBUTOR`. The remaining PRs appear under `internal`, `bots` or `unclassified`. |
| `merged`, `closed_unmerged`, `open` | Outcomes for likely external PRs. Their sum equals `likely_external`. |
| `merged_pct_of_decided` | 100 × merged / (merged + closed unmerged). Pending work stays visible under `open`. Zero decisions produce `null`. |
| `distinct_likely_external_authors`, `distinct_merged_authors` | Number of outside authors submitting work and number with at least one merge. |
| `most_merges_by_one_external_author` | How many merges came from the busiest outside author. Compare this with the total merged. |
| `median_hours_to_merge`, `median_hours_to_decision` | Median elapsed hours from opening to merge or to either kind of decision. |
| `reviews_missing`, `reviewed` | External PRs missing review data and those with a qualifying maintainer review. An explicit empty list counts as supplied data. |
| `median_hours_to_first_maintainer_review` | Median elapsed time across the reviewed PRs only. All medians are `null` without observations. |

Imagine another project with the same eight merges and two closures, but 40 open PRs. Its share among decisions is also 80%, yet only eight of 50 submissions have merged so far. Compare similarly aged cohorts and look at the backlog before choosing where to contribute.

## Input and coverage

Scout accepts a JSON array or an array of pages. Include each PR's positive `number` or canonical pull URL, `created_at`, `state` (`open` or `closed`) and `merged_at` (null when unmerged). In issues exports, the merge field belongs under `pull_request`. Closed unmerged PRs require `closed_at`. Use timestamps with time zones. Keep one snapshot per repository. Conflicting duplicate outcomes are rejected.

Author classification uses `user.type`, a positive integer `user.id`, `author_association` and the optional `[bot]` login suffix. Missing identities, deleted authors and unknown roles go to `unclassified`. GitHub roles are approximate. Inspect automated accounts, release PRs and invitation policies before interpreting the result.

Standard issue and pull lists omit review history. To measure latency, attach the PR's complete REST review array as `reviews` on each record. Use an empty array only when you verified there were no reviews. Scout takes the earliest submitted human review by an `OWNER`, `MEMBER` or `COLLABORATOR` through the decision time. Pending reviews, reviews after closure and ordinary conversation comments do not count.

The report contains dates and aggregate values only. Keep source exports outside the checkout. Small cohorts can still reveal individual activity, so review any numbers you intend to share.

[Back to Mergecraft](../README.md)
