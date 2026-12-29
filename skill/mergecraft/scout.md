# Find work a maintainer wants

## Repository screen

Start from the official owner. Check archived state, default and contribution branches, PR creation policy, CLA, DCO, AI rules, templates, required platforms, contributor limits and whether discussion must precede code. A fork button alone tells you little. If outsiders cannot open PRs, move on. Do not sign agreements for anyone.

Sample recent merges over 30 days, then 90 for smaller projects. Count distinct outside authors as well as PRs. Exclude bots and releases. Look for cross-repository changes by first-time contributors, contributors and unaffiliated authors. Deleted forks and organization roles can distort the sample. Inspect several actual reviews. Report dates, sample size and missing information. For acceptance estimates, follow a cohort opened in the same period and separate pending, merged and closed. A merge-only sample cannot tell you acceptance odds.

Prefer a clear, maintained subsystem you can run locally. Ask which recent fixes earned a quick review and which were declined for scope, missing evidence or policy. Stars are a discovery filter. Prioritize a defect that affects real work.

## Run two searches

Run before coding and immediately before sending. Replace placeholders, search each term separately and inspect the actual patches, comments and closing commits.

    repo:OWNER/PROJECT is:issue "symptom"
    repo:OWNER/PROJECT is:pr is:open "symbol"
    repo:OWNER/PROJECT is:pr is:closed is:unmerged "alternative wording"
    repo:OWNER/PROJECT is:pr is:merged "subsystem"
    git log -S 'symbol' -- path/to/file
    git log --oneline -- path/to/tests

Repeat with the issue number, old names, error fragments, affected platform and opposite operation. Follow linked branches and claims. Read the newest code even if search is empty. Record an overlap table with candidate, shared behavior, material difference and decision. Reuse an existing fix or stop if equivalent. A previously rejected approach needs changed evidence.

## Claim only the slice

When the project requires a claim and public communication is authorized, check the thread again. Describe the failing case, affected surface and planned control test. Leave other people's scope alone. Track expiry. A comment means you requested a task. Only report an assignment after confirmation.
