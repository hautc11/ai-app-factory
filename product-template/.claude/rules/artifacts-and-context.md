# Artifacts and context independence

## The repository is the memory
- Never rely only on conversation history. At the start of every session or task, re-derive state from
  `status.yaml`, `decisions.yaml`, `questions.yaml`, the phase's mandatory inputs and git history.
- Any decision, clarification or approval given in chat is written into the repo before it is acted on:
  `decisions.yaml` (`DEC`), a gate record (approvals) or a `CR-###` (changes to approved work).
- Before stopping, update `status.yaml` (phase states, `next_actions`) and `questions.yaml` so a fresh
  session can continue without this conversation.

## Persisting outputs
- Every phase output is the file declared in `.factory/foundation/workflows/workflow.yaml`, in the format set by
  `.factory/foundation/standards/artifact-standard.md` (structured YAML for machine processing, Markdown for
  human review), committed as `<slug>: P<n> <summary>`.
- Each fact has one canonical artifact; other documents cite IDs instead of copying content.
- Never commit secrets, signing keys, reference APKs, decompiled code or unredacted personal data;
  these paths are git-ignored and must not be force-added.
