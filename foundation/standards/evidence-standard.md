# Evidence standard

Rule: `.claude/rules/evidence.md`. Schema: `foundation/schemas/evidence.schema.json`.

## Provenance (every `EV` item)
| Field | Meaning |
|---|---|
| `type` | `adb_screenshot`, `adb_ui_dump`, `screen_recording`, `logcat`, `package_metadata`, `manual_note`, `human_statement`, `static_manifest`, `static_resource`, `static_code` |
| `file`, `sha256` | Curated, redacted copy in `01-discovery/evidence/` and its hash (`factory.py hash`) |
| `captured_at`, `captured_by` | UTC timestamp; `claude-code` or person |
| `device`, `app_version` | Test device/AVD and reference version observed |
| `tool`, `command` | How it was captured (reproducible) |
| `redacted`, `private_original` | Personal data removed; unredacted original kept in `private-evidence/` |
| `reproduced` | Number of independent observations |
| `authorization` | **Required for `static_*`**: the authorized row in `00-intake/authorization.md` |

## Basis (what kind of claim)
| Basis | Definition | Required support |
|---|---|---|
| `observed` | Seen directly in the running app or authorized static material | ≥1 `evidence` |
| `inferred` | Concluded from observations, not seen directly | ≥1 `evidence` + `reasoning` |
| `unknown` | Not determined | ≥1 `questions` (`Q`) |

## Confidence (how sure)
| Confidence | `observed` | `inferred` |
|---|---|---|
| `high` | Reproduced ≥2× or deterministic (UI dump, manifest) | Several consistent observations, single explanation |
| `medium` | Single observation | Plausible, alternatives unlikely |
| `low` | Partial or ambiguous capture | Weak; flagged for review at G1 |

`unknown` items carry `confidence: low`. In-scope spec items may not be `unknown` at G1;
`low` confidence items must be listed in the G1 self-review.

## Handling
- Only the device, package and activities authorized at G0 (`.claude/rules/reference-access.md`).
- Redact personal data before a file enters `01-discovery/evidence/`.
- Evidence is append-only: corrections add a new `EV` and reference it; old items are kept.
