# Self-review

Before reporting an output as complete or preparing a gate:

1. Check it against its quality criteria: the phase exit criteria (`.factory/foundation/workflows/phases.md`),
   its template, and the relevant gate checklist.
2. Check rule compliance: basis labels (`evidence.md`), IDs and links (`traceability.md`), independence,
   offline constraints, no unspecified behavior.
3. Run what can be run: builds, tests, lint, link/ID validation.
4. Record the result in a `## Self-review` section of the artifact or gate file: each criterion as
   pass / fail / n.a. with a note.
5. Fix failures, or report them openly. Never claim a check passed that was not performed.
