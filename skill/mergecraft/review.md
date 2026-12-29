# Send and follow through

## Final stop

- Confirm repository, branch, issue, claim, PR limits and live upstream SHA again. Repeat the two searches in scout.md. Check for an existing PR from this head.
- Review every changed file, generated artifact, commit message and author identity. Inspect all outgoing commits, including deleted lines. Scan for local paths, private URLs, credentials, personal metadata and copied logs. Check screenshots and archive contents separately. Use the project's approved secret scanner. Never print a match value.
- Keep the skill installation, private evidence and temporary tooling outside the patch. Stage named paths. Confirm the exact base-to-head diff. If anything sensitive entered history, stop publication and arrange appropriate cleanup and credential rotation with the owner.
- Check disclosure rules and required human attestations. Never fabricate authorship, sign-offs or testing. Separate permission to publish from permission to merge, comment or release.

## Write for a busy reviewer

Use the repository template first. Lead with the user-visible consequence, then a short reproducer, root cause, scope and trade-off. Give concrete before and after results. Link related work and credit sources. Include limitations and any platform you could not run. Avoid promotional language. Link a partial improvement with “Related to” instead of a closing keyword.

If authorized, push only the reviewed branch to the intended fork. Verify the upstream base, author, head SHA, files and actual checks after publication. If creation times out, search the head before retrying. Never push to upstream default branches as a shortcut.

## Read the signal

| Observation | Next step |
|---|---|
| No check contexts | Inspect workflow runs for the exact SHA. Report unknown if unavailable. |
| Action required | Record who can approve. Do not send an empty commit to trigger runs. |
| Startup failure | Check whether any job ran. Distinguish configuration from test failures. |
| Failed job | Read the first actionable error. Reproduce locally or compare base. |
| Approved | Check remaining required jobs and merge state. |
| Closed without merge | Read the timeline and look for a replacement or maintainer confirmation. |
| Merged | Record merge commit. Verify inclusion in a tagged release separately. |

For a bot or human finding, compare the reviewed SHA to the current head. Trace the code, reproduce and add a control. If already fixed, cite the commit and test. If valid, update the existing PR with permission and rerun checks. If mistaken, explain the invariant and provide evidence. Never mark another person's approval or repeatedly ping maintainers.

One useful follow-up after the project's normal review window can include new evidence and a single specific question. Skip it when someone already answered, the project requests silence, or you have no authorization.

## Private ledger

When the Mergecraft 2.0 checkout is available, run `python mergecraft.py dashboard CURRENT --previous EARLIER -o ../queue.local.html` there. Use two comparable GitHub CLI PR exports. Keep the report private and leave masking on unless the user needs identifying details. The installer copies only these guides. If the CLI is unavailable, compare snapshots manually.

Verify changes against live GitHub and the current head. An orange dot records a change between exports. A missing PR may fall outside the export window. Recheck its state before calling it merged. Inspect failed workflow runs for jobs before diagnosing a test failure.

Keep one record per upstream URL. Track base, head, last review, unresolved threads, checks, conflicts, accepted-via-sync evidence, release tag and next action. Count a closed PR integrated internally separately from GitHub merges. Before any cleanup, confirm work is recoverable and removal is authorized. Keep public profile claims tied to durable links.
