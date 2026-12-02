# Evidence-driven analysis

Every statement about the reference app or about expected behavior carries a basis label:

| Label | Meaning | Required support |
|---|---|---|
| **Observed** | Seen directly on the device or in authorized static analysis | Link to an `OBS-###` evidence item (screenshot, UI dump, log, note) |
| **Inferred** | Deduced from observations, not seen directly | One-line reasoning + the `OBS-###` it rests on |
| **Unknown** | Not determined | An open question `Q-###` in `STATUS.md` |

- Never present an inference as an observation, or fill an unknown with an assumption.
- An `Unknown` item cannot become a requirement until a human resolves it; the resolution is recorded
  (decision in `decisions.md` or a `CR-###`) and the label updated.
- Evidence items live in `01-discovery/evidence/`; unredacted originals stay in git-ignored
  `private-evidence/` (see `reference-access.md`).
