# Independence standard

Used in gate reviews G2 (design) and G4 (implementation). Each item must be answered with evidence.

## Visual identity
- [ ] Product name, logo and app icon are original and not confusingly similar to the reference.
- [ ] Color palette and typography differ meaningfully from the reference.
- [ ] No reference icons, illustrations, images, sounds or animations are used.
- [ ] Screen layouts were designed from the spec, not traced from reference screenshots.
- [ ] UI copy is newly written; no distinctive reference phrases.

## Implementation
- [ ] No code copied from decompiled reference sources (if static analysis occurred).
- [ ] No resources (`res/`, assets, strings) extracted from the reference APK.
- [ ] Package name / applicationId is unique to the product.
- [ ] All third-party dependencies and assets have compatible licenses, listed in `07-release/licenses.md`.

## Behavior (expected to match)
- [ ] Every in-scope `F-###` / `BR-###` is implemented or explicitly descoped at G1.
