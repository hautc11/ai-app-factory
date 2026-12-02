# Test-driven verification

- Expected behavior is fixed **before** implementation: in P4 every in-scope `F`, `FL`, `BR` and `NFR`
  gets test cases `TC-###` (steps + expected result) in `04-architecture/test-plan.yaml`. It is approved
  at G3 and becomes the verification baseline.
- In P5, write the automated test for a `TC-###` before or together with the code it verifies
  (red → green → refactor); each test names its `TC-###` (`test_ref`).
- Levels: unit for business rules, integration for persistence, UI for critical flows; manual cases
  only where automation is impractical, still recorded with results.
- Every run is recorded in `06-verification/test-results.yaml`; failures and blocked tests are reported
  in `verification-report.md` with cause — never omitted.
- Changing expected results follows `spec-driven.md`.
