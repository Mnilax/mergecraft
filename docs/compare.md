# Test Comparison

Run the same tests on two revisions. Did the failing assertion start passing, disappear from the run, or get skipped? Did the runner exit with an error after the last assertion?

```sh
python mergecraft.py compare examples/before.json examples/after.json --positions
```

The [before](../examples/before.json) and [after](../examples/after.json) reports are synthetic. Test 1 now keeps a score of zero. All six cases pass, so you get `fixed: 1` and a `clean` verdict. Swap the reports to see a regression. The command reads files and prints JSON to stdout. It never runs tests or contacts a service.

## Collect comparable evidence

1. Run the new regression and a nearby control against the unchanged implementation. Keep the test files and environment the same for the second run.
2. Record each revision, test command, runner version and **actual process exit code**. Save each report separately. In a shell capture `$?` immediately after the test runner, or `$LASTEXITCODE` in PowerShell.
3. Use the same reporter and stable suite names. A moved suite or a different checkout path in a Vitest suite name can produce one missing case and one added case. Inspect those pairs locally.

```sh
python mergecraft.py compare ../before.local.xml ../after.local.xml --before-exit 1 --after-exit 0
```

Here the baseline runner exited with 1 and the candidate exited with 0. Substitute the codes you actually observed. If either is unknown, leave it out and the verdict will be `review`.

## Read the result

| Output | How to use it |
|---|---|
| `fixed` | A failed or errored test now passes under the same identity. |
| `new_failures` | Failures without a matching baseline failure, including added tests. |
| `existing_failures` | The same test failed twice. Compare the private traces before attributing a cause. |
| `added`, `missing` | One side has no test with that identity. |
| `untested`, `newly_skipped` | Missing or skipped candidate cases, and the subset that ran before but now skip. |
| `ambiguous` | An identity occurred more than once. Give parameterized cases distinct names. |
| `unhandled_errors` | New, matching and cleared runner errors, counted with repetitions. Matching uses the full supplied string or JSON object. |
| `before`, `after` | Per-side totals, duplicate rows beyond the first, the exit code, and flags for incomplete reports and exit-only failures. |

These counts can overlap. An added failing test increments both `added` and `new_failures`. Ambiguous identities are excluded from pairwise counts. Use `--positions` for one-based test ordinals in report order. They identify rows locally without printing test names, file paths or logs.

| Exit | Verdict | Meaning |
|---|---|---|
| 0 | `clean` | Both reports have recorded exit codes and executed tests. The candidate passed every test and exited with zero. No missing or ambiguous cases, incomplete reports, unexplained baseline exit or remaining runner errors. |
| 1 | `review` | Inspect the counts before making a claim. This includes unchanged failures, skipped candidate tests and nonzero candidate exits. |
| 2 | Invalid input | Check the report files, exit codes and schema. Diagnostics go to stderr. |

For example, five identical runner errors in each report yield `existing: 5` under `unhandled_errors` and a `review` verdict even if every test passed. A clean comparison can have zero fixes. It does not establish that the right bug was tested or grant permission to publish.

## Supported reports

- **JUnit XML** with `testsuite` or `testsuites` roots. Identity combines the nested suite names, testcase class and name. Failure, error and skipped elements are recognized. Counter mismatches, suite-level error elements and rerun markers require review. XML with a DTD or entity declarations is rejected.
- **Vitest-style JSON** with `testResults[].name` and `assertionResults[]` containing `fullName` and `status`. Use stable file paths. A reporter may omit runner exceptions, so always capture the exit code.
- **Compact JSON** as below. Use `passed`, `failed`, `error` or `skipped`. The suite is optional. The pair of suite and name identifies a case. Add `unhandled_errors` as an array of strings or objects with a message. Repeated errors count separately.

```json
{
  "exit_code": 1,
  "tests": [
    {"suite": "parser", "name": "blank input", "status": "failed"},
    {"suite": "parser", "name": "one word", "status": "passed"}
  ],
  "unhandled_errors": []
}
```

Use UTF-8 files. If a JSON exit code and its CLI flag disagree, comparison stops. Keep original reports private. Review even the aggregate output before sharing it.

[Back to Mergecraft](../README.md)
