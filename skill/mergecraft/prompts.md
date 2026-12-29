# Copy a brief

Replace angle brackets. Each brief assumes the Mergecraft skill is loaded. These prompts do not grant publication permission.

### 01 · Scout
Compare `<projects>` over 30 and 90 days. Show outside authors, recency, review activity, contribution restrictions and local test feasibility. Give me three concrete candidates and a reason to reject each.

### 02 · Read a project
Map `<repo>` from user action to implementation and tests. Summarize the contribution rules and the reasons five similar PRs were accepted or closed. Cite URLs.

### 03 · Check ownership
Search issues, active claims, open, closed and merged PRs for `<symptom>`. Include alternate names, code history and linked patches. Explain any remaining difference before writing code.

### 04 · Challenge a bug
Try to prove `<behavior>` intentional. Read docs, caller expectations, tests and history. Give the shortest public-API reproduction or tell me why to drop it.

### 05 · Patch
Reproduce `<issue>` on a pinned base. Add the failing regression first. Keep the diff focused. Verify the fix, a negative control and a neighboring subsystem. Stop before publishing.

### 06 · Stress a lifecycle
Walk one resource through creation, two consumers, partial removal, failed replacement, retry and final disposal. Count ownership changes. Identify the first broken invariant.

### 07 · Verify a performance claim
Measure `<operation>` on identical inputs before and after. Separate warm and cold runs. Show sample count, median, spread, resource cost and what the test cannot establish.

### 08 · Prepare visual evidence
Record the same interaction on base and head. Match viewport, scale, theme and data. Inspect each frame for private details, crop consistently and describe the observed difference. Keep files local.

### 09 · Resolve drift
Compare `<branch>` with current upstream. Preserve both intended behaviors. Explain each conflict resolution and rerun affected tests. Do not overwrite another contributor's work.

### 10 · Audit the outgoing patch
Read every outgoing commit as a maintainer. Rank correctness, compatibility, scope, attribution and privacy concerns. Identify missing tests. Return a send or hold verdict with evidence.

### 11 · Draft the PR
Use the upstream template. Write a short English title, concrete symptom, reproduction, explanation, before/after evidence and limitations. Check links and base branch. Do not send.

### 12 · Triage CI
Inspect runs for `<head SHA>`. Separate approval gates, infrastructure failures, skipped checks and product regressions. Quote only sanitized relevant diagnostics. Recommend the smallest useful action.

### 13 · Respond to review
Check `<thread>` against the exact reviewed revision and current head. Reproduce it. If resolved, cite the test and commit. Otherwise prepare a fix with a control. Draft one concise reply.

### 14 · Check the portfolio
Refresh `<PR URLs>`. Sort by action needed. Distinguish merged, accepted by internal sync, released, approved, waiting, blocked and closed. Link evidence and avoid double counting.

### 15 · Resume tomorrow
Write a private handoff outside the checkout. Include branch, SHA, verified commands, unfinished checks, unresolved questions and the next reversible step. Omit machine identity and sensitive data.

### 16 · Break the first fix
Take the smallest failing case for `<bug>`. Find a second input or event order where the obvious fix would break a working path. Predict the result on base, first fix and final patch. Run the same assertions on each available revision and label any predictions you could not verify.
