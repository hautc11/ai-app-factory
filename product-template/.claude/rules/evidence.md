# Evidence-driven analysis

Every claim about the reference app or expected behavior distinguishes **observed facts**, **inferred
behavior** and **unknown behavior** via `basis` + `confidence`, with provenance:

| Basis | Required support |
|---|---|
| `observed` | ≥1 evidence item `EV-###` |
| `inferred` | ≥1 `EV-###` + written reasoning |
| `unknown` | ≥1 open question `Q-###` (`questions.yaml`) |

- Never present an inference as an observation, or fill an unknown with an assumption.
- An `unknown` item cannot become an in-scope requirement until a human resolves it (`DEC-###` in
  `decisions.yaml` or an approved `CR-###`) and its basis is updated.
- Provenance fields, evidence types, confidence definitions and handling:
  `.factory/foundation/standards/evidence-standard.md`.
