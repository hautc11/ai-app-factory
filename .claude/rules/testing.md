# Test-driven verification

- Expected behavior is fixed **before** implementation: in P4 every in-scope `F`, `BR` and `FL` gets
  test cases `TC-###` with preconditions, steps and expected results in `04-architecture/test-plan.md`.
  The test plan is approved at G3 and becomes the baseline.
- In P5, write the automated test for a `TC-###` before or together with the code it verifies
  (red → green → refactor). Each automated test names its `TC-###`.
- Prefer: unit tests for business rules, integration tests for persistence, UI tests for critical flows;
  manual test steps only where automation is impractical, and they are still recorded with results.
- Report results faithfully: failures and skipped tests are listed in `06-verification/test-report.md`
  with output, never omitted.
- Changing expected results follows `spec-driven.md` (change control).
