![Mergecraft — From a failing test to a reviewable patch](assets/cover.svg)

<p align="center"><b>Codex &nbsp; · &nbsp; Claude Code &nbsp; · &nbsp; Antigravity &nbsp; · &nbsp; T3 Code</b></p>
<p align="center"><a href="#install">Install</a> &nbsp; / &nbsp; <a href="skill/mergecraft/prompts.md">15 prompts</a> &nbsp; / &nbsp; <a href="#try-it">Try it</a> &nbsp; / &nbsp; <a href="#check-the-patch">Check the patch</a></p>

An agent skill and two small Python tools for contributing to open source. Find projects that review outside work, prove a bug on the current branch and bring the reviewer a patch they can verify.

> **A good first task**
>
> “Look at the last 30 days of outside contributions. Find one reported problem I can reproduce locally. Show me the closest existing fix and the test that would tell them apart. Stop before editing.”

## Install

Python 3.10+ and Git. No pip dependencies. The installer copies five Markdown files. It never writes to your home directory unless you explicitly select it.

```sh
git clone https://github.com/Mnilax/mergecraft.git
cd mergecraft
python mergecraft.py install codex --project ../my-project
python mergecraft.py install codex --project ../my-project --apply
```

Replace `../my-project` with an existing folder. The first command previews the destination. Use a personal workspace or an adjacent scratch project to keep agent files out of upstream PRs.

| Agent | Install target | How to load |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `codex` | Ask for `$mergecraft` in the workspace |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude` | Invoke `/mergecraft` |
| [Antigravity](https://antigravity.google/docs/skills/) | `antigravity` | Ask the agent to use Mergecraft |
| T3 Code or another editor | `portable` | Tell your provider to read `.mergecraft/mergecraft/SKILL.md` and follow its linked guides |

Codex and Antigravity share `.agents/skills/mergecraft`. Claude Code uses `.claude/skills/mergecraft`. T3 Code can also use its underlying agent's installation. If your client caches skills, start a new session. No automatic discovery is assumed for portable mode.

**Update or remove** · Inspect the installed folder and keep any local edits. Move that folder aside before reinstalling. Delete only the five installed files to uninstall. Existing, modified installations are never overwritten.

## Try it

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

1. Count effects on each camera, not just entries in the registry.
2. Removing the first duplicate shifts the array. The next removal drops C.
3. Build a separate list of attachments while registering cameras.
4. Verify one effect each, an untouched caller array and intentional repeats when filtering is off.

A reviewer can now check both the symptom and the contract in a single test.
</details>

## Measure outside activity

Optional. Use an existing GitHub CLI session and a public repository. Replace the owner, project and date. The shell pipe keeps the API response out of the working tree.

```sh
gh api --paginate --slurp "repos/OWNER/PROJECT/issues?state=closed&since=2026-01-01T00:00:00Z&per_page=100" | python scout.py --since 2026-01-01
```

The issues endpoint filters by last update. Use the same UTC date twice so the script also filters by actual merge date. It reports merged PRs in the sample, distinct likely outside authors and concentration. GitHub associations are approximate. Inspect roles and automation manually. The result is not an acceptance rate.

## Check the patch

Run inside a clean contribution checkout after committing locally. Fetch the intended upstream branch first. Keep the notes file private and outside the checkout. Adjust the script path and remote name to fit your layout.

```sh
python ../mergecraft/mergecraft.py check --base upstream/main > ../review.local.json
# Fill in the empty evidence fields, then verify the same snapshot.
python ../mergecraft/mergecraft.py check --base upstream/main --notes ../review.local.json
```

The check compares commit IDs and changed paths, runs Git's whitespace check and rejects missing notes or dirty state. If upstream moves, inspect the changes and regenerate the notes. It cannot certify test truth, detect every secret, fetch upstream or grant publication permission.

## Privacy and limits

The scripts have no telemetry, API client or automatic publishing. The installer is offline. The check calls local Git. The optional `gh` example contacts GitHub. Your agent and provider have their own permissions and data handling. Review the [publication checklist](skill/mergecraft/review.md#final-stop) before sharing anything.

Run `python -m unittest discover -s tests -v` for temporary-project tests. The kit tests file placement and Git evidence locally. Native agent loading depends on the client and version.

[MIT license](LICENSE) · Contributions welcome. Include a failing case and a control. Use synthetic data only.
