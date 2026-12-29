![Mergecraft — From a failing test to a reviewable patch](assets/cover.svg)

<p align="center"><b>Codex &nbsp; · &nbsp; Claude Code &nbsp; · &nbsp; Antigravity &nbsp; · &nbsp; T3 Code</b></p>
<p align="center"><a href="#install">Install</a> &nbsp; / &nbsp; <a href="docs/dashboard.md">PR Dashboard</a> &nbsp; / &nbsp; <a href="docs/scout.md">Repository Scout</a> &nbsp; / &nbsp; <a href="docs/compare.md">Test Comparison</a> &nbsp; / &nbsp; <a href="skill/mergecraft/prompts.md">16 prompts</a> &nbsp; / &nbsp; <a href="#selected-merged-prs">Merged PRs</a></p>

**Give your coding agent a bug report. Get back a failing test, a focused patch and the evidence to review it.** Mergecraft also helps you find projects that accept outside work and spot overlapping fixes before you write code.

The [skill](skill/mergecraft/SKILL.md) works with any language your agent can read. The examples below span **Swift, TypeScript, Rust, Python and JavaScript**. Use the target project's own compiler, test runner and pinned dependencies.

## Mergecraft 2.0

**Which PRs need your attention today?** Open a local review queue, filter by what changed and see the next step for each patch. Try the three tools together from the checkout with Python 3.10+ and synthetic data.

```sh
python mergecraft.py dashboard --demo
```

Open `mergecraft.local.html` in a browser. Select **Changes only** to narrow twelve PRs to five. Open a row for review details, CI and a suggested next step. Everything fits in a single HTML file. No server, packages or account required.

[![Mergecraft PR Dashboard with five updates, a repository sample and two test reports](assets/dashboard.png)](docs/dashboard.md)

| Tool | Question | Example result |
|---|---|---|
| [PR Dashboard](docs/dashboard.md) | Which PRs need a fix, and which are waiting on someone else? | **3 need action** · 4 waiting · 4 merged · 1 closed |
| [Repository Scout](docs/scout.md) | How often does a project merge outside contributions? | **8 merged** · 2 closed · 3 still open. Six different contributors landed a change. |
| [Test Comparison](docs/compare.md) | Did the patch fix the failure or just stop running the test? | **1 fixed** · 6 passing · 0 missing. The runner exited successfully. |

```sh
python mergecraft.py scout examples/cohort.json --since 2026-03-01 --until 2026-03-31
python mergecraft.py compare examples/before.json examples/after.json --positions
```

Scout reports **80% of decided PRs** in this example. The three open PRs stay visible and outside that denominator. Test Comparison reads JUnit XML or JSON and checks runner exit codes separately. Swap the two reports to see a regression and a nonzero exit.

The [dashboard guide](docs/dashboard.md) covers GitHub CLI exports, comparing snapshots and adding both reports. Project names, PR numbers and titles are hidden by default. Keep your exports and reports outside the repository.

The CLI stays in this checkout. The [installer](#install) copies only the agent guides.

| What you want to do | What you need |
|---|---|
| Read guides or [copy prompts](skill/mergecraft/prompts.md) | Markdown only |
| Install the skill or run the demo | Python 3.10+ · standard library only |
| View a PR dashboard | A browser with JavaScript enabled · works offline |
| Check a committed patch | Python 3.10+ and Git |
| Measure outside contributions | Python 3.10+ and GitHub API pages · optional `gh` to fetch them |

> **A good first task**
>
> “Look at the last 30 days of outside contributions. Find one reported problem I can reproduce locally. Show me the closest existing fix and the test that would tell them apart. Stop before editing.”

## Install

Clone the kit beside your project. The installer previews its destination and copies five Markdown files only when you pass `--apply`.

```sh
git clone https://github.com/Mnilax/mergecraft.git
cd mergecraft
python mergecraft.py install codex --project ../my-project
python mergecraft.py install codex --project ../my-project --apply
```

Replace `../my-project` with an existing folder and `codex` with the target below. Use a personal workspace or an adjacent scratch project to keep agent files out of upstream PRs.

| Agent | Install target and invocation |
|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `codex` · Use `$mergecraft` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude` · Invoke `/mergecraft` |
| [Antigravity](https://antigravity.google/docs/skills/) | `antigravity` · Ask for the skill by name |
| T3 Code or another editor | `portable` · Point the agent at the file below |

**Portable mode** · Ask the agent to read `.mergecraft/mergecraft/SKILL.md` and follow its linked guides. T3 Code can also use its underlying agent's installation.

Codex and Antigravity share `.agents/skills/mergecraft`. Claude Code uses `.claude/skills/mergecraft`. If your client caches skills, start a new session.

**Update or remove** · Inspect the installed folder and keep any local edits. Move that folder aside before reinstalling. Delete only the five installed files to uninstall. Existing, modified installations are never overwritten.

## Try it

**How does a score of 0 turn into 123?** Two sites link to the same story. The primary source gives it zero points. The other gives it 123. A fallback written with `or` silently swaps the score.

```sh
python examples/zero_score.py
```

```text
Primary           Expected    Original   First try    Repaired
Zero                     0       123 *           0           0
Missing key            123         123         123         123
Explicit null          123         123      None *         123
Positive                 7           7           7           7
```

The asterisks mark wrong results. The first fix uses a dictionary default. That saves zero but misses an explicit null. The final version fills only missing or null scores. This [standalone example](examples/zero_score.py) uses synthetic data inspired by [Horizon #396](https://github.com/Thysrael/Horizon/pull/396). It runs offline.

**Try this with your agent**

> Read the three implementations. Predict which inputs will fail before running the demo. Explain why the first fix looks correct if you only test zero. Suggest one more control and show the expected result.

## Selected merged PRs

A few of [my contributions](https://github.com/Mnilax) that shaped this workflow. Each link opens the original PR with its test evidence.

| Project | Language | What to look for |
|---|---|---|
| [Telegram #4115](https://github.com/TelegramMessenger/telegram-macos/pull/4115) | Swift | Compare 648 inputs before and after a math layout refactor. Line breaks and dimensions stayed identical. |
| [T3 Code #64864](https://github.com/pingdotgg/t3code/pull/64864) | TypeScript | Preview `go.mod` as text when Windows labels it as video. Keep the MPEG type for `clip.mod`. |
| [Google VROOOM #52](https://github.com/google/vrooom/pull/52) | Rust | Check integer cube map corners against Mesa. Correct results went from 12/16 to 16/16. |
| [Babylon.js #19550](https://github.com/BabylonJS/Babylon.js/pull/19550) | TypeScript | Release each of five shared rendering passes exactly once, with zero cameras or two. |
| [GitHub Awesome Copilot #4339](https://github.com/github/awesome-copilot/pull/4339) | JavaScript | Read a generated skill back from YAML. Colons, hashes and line breaks must survive. |
| [RAGFlow #20686](https://github.com/infiniflow/ragflow/pull/20686) | TypeScript | Preserve a JSON field named `__proto__` in nested records and arrays during export. |
| [Horizon #396](https://github.com/Thysrael/Horizon/pull/396) | Python | Reverse the two sources. The primary story must keep its zero score in either order. |

## Choose a task

| Phase | Ask the agent | Output |
|---|---|---|
| [Scout](skill/mergecraft/scout.md) | Who accepts patches like this? | Recent examples, access rules, overlap table |
| [Prove](skill/mergecraft/prove.md) | What breaks on an untouched checkout? | Small fixture and a failing assertion |
| [Repair](skill/mergecraft/prove.md#case-patterns) | What else relies on this behavior? | Focused change and a control test |
| [Review](skill/mergecraft/review.md) | Is this safe and ready to send? | Exact diff, limitations and a decision |
| [Follow up](skill/mergecraft/review.md#read-the-signal) | What still needs my attention? | CI triage, review replies and merge evidence |

<details>
<summary><b>Worked example · The third camera gets no effect</b></summary>

A rendering pipeline accepts A and B. The next request passes A, B and C with duplicate filtering enabled. The registered cameras include C, yet C renders without the effect.

1. Count effects on each camera as well as entries in the registry.
2. Removing the first duplicate shifts the array. The next removal drops C.
3. Build a separate list of attachments while registering cameras.
4. Verify one effect each, an untouched caller array and intentional repeats when filtering is off.

A reviewer can now check both the symptom and the contract in a single test.
</details>

## Measure outside activity

Use [Repository Scout](docs/scout.md) to compare projects over the same opening dates. The original `scout.py` command below is still available for a narrower question about completed merges.

Optional. Use an existing GitHub CLI session and a public repository. Replace the owner, project and date. The shell pipe keeps the API response out of the working tree.

```sh
gh api --paginate --slurp "repos/OWNER/PROJECT/issues?state=closed&since=2026-01-01T00:00:00Z&per_page=100" | python scout.py --since 2026-01-01
```

The issues endpoint filters by last update. Use the same UTC date twice so the script also filters by actual merge date. GitHub associations are approximate. Inspect roles and automation manually.

<details>
<summary><b>How to read a sample</b></summary>

Imagine two projects with 20 likely outside merges each. One accepted 19 from the same person. The other accepted work from 14 people. Start with the second project and read a few reviews of changes like yours.

Compare `distinct_likely_external_authors` and `most_merges_by_one_external_author` over the same period. Neither tells you the odds of acceptance. For that, track PRs opened in a fixed window and separate merged, closed and still pending.
</details>

## Check the patch

Run inside a clean contribution checkout after committing locally. Fetch the intended upstream branch first. Keep the notes file private and outside the checkout. Adjust the script path and remote name to fit your layout.

```sh
python ../mergecraft/mergecraft.py check --base upstream/main > ../review.local.json
# Fill in the empty evidence fields, then verify the same snapshot.
python ../mergecraft/mergecraft.py check --base upstream/main --notes ../review.local.json
```

The check compares commit IDs and changed paths, runs Git's whitespace check and rejects missing notes or dirty state. Keep the generated `base`, `head` and `paths` intact. Save the JSON as UTF-8. If upstream moves, inspect the changes and regenerate the notes.

<details>
<summary><b>What belongs in the nine evidence fields?</b></summary>

| Fields | Record |
|---|---|
| `issue`, `scope` | Who sees the problem, how to trigger it and which behavior must stay unchanged |
| `before`, `after` | The same command on both revisions, the failed assertion and the new result |
| `controls`, `limitations` | A nearby case that still works, plus untested platforms or skipped checks |
| `duplicates`, `rules` | The closest related PR, the remaining gap and applicable contribution rules |
| `privacy` | What you inspected in the outgoing commits and any attachments |

The script checks that these notes are present. Review their accuracy, inspect for secrets and confirm permission to publish separately.
</details>

## Privacy and limits

The scripts have no telemetry, API client or automatic publishing. The installer is offline. The check calls local Git. The optional `gh` examples contact GitHub. A dashboard built with `--details` contains real titles and can open a PR on GitHub when you follow its link. Your agent and provider have their own permissions and data handling. Review the [publication checklist](skill/mergecraft/review.md#final-stop) before sharing anything.

Run `python -m unittest discover -s tests -v` for temporary-project tests. The kit tests file placement and Git evidence locally. Native agent loading depends on the client and version.

[MIT license](LICENSE) · Contributions welcome. Include a failing case and a control. Use synthetic data only.
