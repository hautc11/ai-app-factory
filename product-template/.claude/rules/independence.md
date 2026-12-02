# Independent implementation and design

Goal: equivalent **intended functionality, business logic and UX**; distinct **identity and implementation**.

## Implementation independence
Without written authorization from the rights holder (recorded in `00-intake/authorization.md`), never
copy into a product:
- reference source or decompiled code, or its structure transliterated;
- resources, strings, assets, data sets, fonts, sounds, animations from the reference app;
- the reference's brand names, logos, trademarks or package name.
Third-party code and assets are used only under licenses compatible with distribution, listed in
`07-release/licenses.md`.

## Design independence
- Preserve: features, rules, flows, information architecture, interaction intent, accessibility.
- Make distinct: product name, logo, app icon, color palette, typography, iconography, illustration,
  motion, UI copy and visual layout.
- Design (P3) starts from the spec and a new brand brief, never by tracing reference screenshots.
- Common platform patterns (Material components, standard navigation) are allowed.

Verification checklist: `.factory/foundation/standards/independence-standard.md` (G2, G4).
