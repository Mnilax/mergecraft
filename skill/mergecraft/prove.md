# Build a falsifiable case

Pin the reviewed base SHA, platform, toolchain and fixture. Use an isolated checkout with no personal data. Inspect build hooks and dependencies before running unfamiliar code. Prefer the pinned toolchain and project test runner. Never require real credentials for a synthetic regression.

## Red → green → control

1. Write one sentence a user could verify. Example: after attaching cameras A and B, adding [A, B, C] in unique mode leaves C without an effect.
2. Use the public entry point and the real data path. Run the new assertion on unmodified production code. Check the right reason failed. A missing dependency proves nothing.
3. Change the narrowest owner of the invariant. Trace siblings, caches, cleanup and retry paths. Avoid formatting churn, dependency updates and unrelated cleanup.
4. Run exactly the same reproducer. Then cover a neighboring behavior that must remain valid. For the camera example, C gets exactly one pass, the supplied list survives and deliberate repeats still work outside unique mode.
5. Run related suites, formatter checks, lint, types and required build steps. Compare any failure on the same base with the same environment. Preserve raw output privately. Only call a failure pre-existing when the diagnostic matches.
6. Rebase safely when needed. Never discard unknown edits. Repeat affected tests after conflict resolution. Record exact commands, counts, skips and platform limits.

## Case patterns

| Symptom | Probe | Control |
|---|---|---|
| First run fails | Absent, null and empty configuration | Reload two entries and preserve selection |
| Streaming duplicates | Drain after producer completion | Compare initial state, deltas and final snapshot |
| Cache survives failed save | Fail before publish, switch scope, retry | A cleanup failure after publication leaves good data usable |
| Rebuild touches locked output | Hold a read-only handle on identical fixture | Repair different bytes with equal length and restored timestamp |
| Resource lifetime | Attach two consumers, remove one, dispose twice | Surviving consumer works and release happens once |
| Delayed registration | Add a consumer and remove the previous owner in the same turn | Repeat after readiness, then check final disposal in both orders |
| Merged records | Try a missing key, explicit null, zero and a positive value | Reverse source order while keeping the same primary record |
| UI regression | Same input, viewport, theme, scale and build flags | Exercise keyboard, accessibility and adjacent modes |

For performance, separate cold and warm runs, pin workload and settings, report repetition count, median, variability and the measured boundary. Never extrapolate a helper benchmark to the full product. For UI work compare actual before/after captures, crop private details and inspect the exported images. Follow project rules for testing the full app.
