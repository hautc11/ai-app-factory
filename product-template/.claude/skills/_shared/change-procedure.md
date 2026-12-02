# Change procedure (CR lifecycle) — /app-change creates, /app-approve decides, /app-next applies

Not a skill. `F` = `.factory/bin/factory`, `<p>` = `.`. Rules: `.claude/rules/spec-driven.md`,
`quality-gates.md`; states and invalidation: `.factory/foundation/workflows/lifecycle.md`.

```
/app-change "<description>"  →  CR-### pending  →  /app-approve CR-### approved|rejected <name>
   approved → /app-next (action apply_cr) → artifacts edited, versions bumped, CR applied, phases stale
            → /app-next (run_skill of the earliest stale phase) → gate re-prepared → /app-approve G<n> …
   rejected → nothing changes
```

## Create (owner: /app-change)
1. Map the description to the IDs it changes (`F`/`FL`/`BR`/`E`/`NFR`/`S`/`ST`/`T`/`TC`) by reading the
   spec, screens, backlog and test plan; or to artifact paths when no ID fits (e.g. `03-design/theme.json`).
   Unclear → ask; never guess the scope.
2. `F cr-impact <p> --ids … [--artifacts …]` → show the traced impact (affected IDs, approved artifacts,
   stale gates and phases, test cases, tasks). Ask the human to confirm the scope if it is broader than expected.
3. `F cr-new <p> --title "…" --change "…" --reason "…" --ids … [--artifacts …]` → `changes/CR-###.md`
   with the next free ID, `status: pending`, impact table (from the same trace links as `F trace`).
   It refuses when nothing approved is affected (then no CR is needed: change it in its phase).
4. `F trace <p>`, `F check <p>` (0 errors), commit `<slug>: CR-### raised`. Stop and tell the human the exact
   command: `/app-approve CR-### approved <name>` or `/app-approve CR-### rejected <name>`.

## Apply (owner: /app-next when `F next` returns `apply_cr`)
Only for `status: approved`. Rejected CRs are never applied and change nothing.
1. Read the CR (Change, Reason, Impact). Edit only its `affects_artifacts`, exactly as described; record
   any new decision as `DEC`. If the change needs more than the approved scope → stop: draft a new CR.
2. In every changed artifact bump `version` (+1) and set `status: draft` (`meta` / frontmatter); cite the
   CR where the artifact records changes (spec items: `reasoning` or a `cr` note; Markdown: a line in its
   self-review).
3. `F check <p>`: no `APPROVAL` or `VERSION` errors (`STALE` warnings are expected).
4. `F cr-applied <p> --cr CR-###` → CR `applied` with the changed artifacts and versions; affected phases
   `stale` in `status.yaml`; `next_actions` names the re-preparation.
5. `F check <p>` → 0 errors. Commit `<slug>: CR-### applied`. Stop.
6. Re-preparation is the existing flow: the next `/app-next` returns `run_skill` for the earliest stale
   phase; its final skill reworks, runs the independent review and re-prepares the gate
   (`gate-procedure.md` §Prepare moves the old decision into `history`).
