# Independent review procedure (phase skills, /app-review)

Not a skill. Used by protocol step C.3a of every phase skill whose registry entry
(`phase-skills.yaml`) names a `reviewer`, and by `/app-review`. `F` = `.factory/bin/factory`.

## Why
Self-review is done by the author. The reviewer is a separate subagent (`.claude/agents/<reviewer>.md`)
with fresh context and read-only access to the artifacts; it judges the outputs against the phase
contract and rules, and its findings are persisted as a review record that gates depend on.

## Steps (orchestrating agent)
1. Outputs committed; note `git rev-parse --short HEAD` as `<sha>`.
2. Next record number: `reviews/<skill>-NN.md`, NN = highest existing + 1 (two digits, from 01).
3. Launch the reviewer with the Agent tool (`subagent_type` = registry `reviewer`). Brief it with only:
   skill, phase, `<sha>`, the record path to write, and the output paths from the registry `produces`.
   Do not pass your own conclusions or the self-review.
4. The reviewer writes `reviews/<skill>-NN.md` from `reviews/_template.md` and returns its verdict.
   Do not edit the record's findings or verdict. You may append a `## Dispositions` section
   (finding ID → fixed in `<commit>` / disputed with reason / deferred as `Q-###`).
5. `F check .` (validates the record's frontmatter). Commit `<slug>: P<n> review <skill>-NN`.
6. Verdict handling:
   | Verdict | Next |
   |---|---|
   | `pass` | continue (gate preparation or stop) |
   | `pass_with_findings` | fix or disposition every `major`; `minor` may be deferred; continue |
   | `fail` | fix the `blocking` findings, postflight, commit, new review (back to step 1) |
   A finding you dispute stays open; two consecutive `fail` verdicts on it → stop and ask the human.

## Record contract (`.factory/foundation/schemas/review-record.schema.json`)
Frontmatter: `product`, `artifact: review`, `skill`, `phase`, `reviewer`, `reviewed_at`, `commit`,
`verdict` (`pass` | `pass_with_findings` | `fail`), `findings: {blocking, major, minor}` (counts).
Body: `## Scope`, `## Findings` (table `| ID | Severity | Where | Finding | Suggested fix |`, IDs `RF-01…`),
`## Checks run`. `fail` ⇔ at least one `blocking` finding.

## Gate rule
`F gatecheck` refuses a gate when, for any skill of a covered phase with a reviewer, the latest record is
missing or `fail`. `F status` / `/app-next` report a missing review as the next step.
