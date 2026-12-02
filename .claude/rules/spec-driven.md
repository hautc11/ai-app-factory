# Spec-driven development and change control

## Build only what is specified
- Implement only requirements in the **approved** functional spec (G1) and approved change requests.
- User-visible behavior not in the spec is a gap: record a `Q-###` or draft a `CR-###`; do not invent it.
- Purely technical choices that are invisible to the user belong in the architecture (`architecture.md`, `DEC` with category architecture), not the spec.

## Change control for approved artifacts
An artifact is *approved* once its gate is approved. Approved specs, designs, test plans and expected
results change only through a change request:
1. Draft `products/<slug>/changes/CR-###.md` (template `changes/_template.md`):
   what changes, why, affected IDs, impact on tests.
2. A human approves it (same rule as gates, see `quality-gates.md`).
3. Apply the change, bump the artifact `version`, reference the CR in the commit, and re-review the
   gates that become stale (`foundation/workflows/lifecycle.md`).

## Never silently change the target to make tests pass
When a test fails, fix the implementation. If the spec or expected result itself seems wrong, stop and
raise a `CR-###`. Editing assertions, expected values, approved spec text, or skipping/disabling/deleting
tests to turn a run green is forbidden without an approved CR.
