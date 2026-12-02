# Product folder layout

```
products/<slug>/
├── STATUS.md              current phase, gates, next actions, open Q-###
├── decisions.md           dated product decisions (incl. ones made in chat)
├── traceability.md        ID matrix: OBS → F/BR/FL/S/E → T → TC → result
├── 00-intake/             product-brief.md, authorization.md
├── 01-discovery/          reference-inventory.md, flows.md, evidence/
├── 02-spec/               functional-spec.md, offline-strategy.md
├── 03-design/             brand-brief.md, tokens/, figma.md, screens/
├── 04-architecture/       architecture.md, adr/, backlog.md, test-plan.md
├── 05-implementation/     progress.md
├── 06-verification/       test-report.md, independence-review.md
├── 07-release/            release-notes.md, licenses.md, store-listing.md
├── gates/                 G0.md … G5.md
├── changes/               CR-###.md
├── app/                   Android project (P5)
├── reference-app/         git-ignored: raw/, apk/, decompiled/
└── private-evidence/      git-ignored: unredacted captures
```
