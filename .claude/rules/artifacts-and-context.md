# Artifacts and context independence

## The repository is the memory
- Never rely only on conversation history. At the start of every session or task, re-derive state from
  `products/<slug>/STATUS.md`, the phase input artifacts and git history.
- Any decision, clarification or approval given in chat is written into the repo before it is acted on:
  `decisions.md` (product decisions), gate files (approvals) or `CR-###` (changes to approved work).
- At the end of a work session, update `STATUS.md` (current phase, done, next actions, open `Q-###`)
  so a fresh session can continue without this conversation.

## Persisting outputs
- Every phase output is a file under `products/<slug>/` per `foundation/standards/artifact-conventions.md`,
  committed with message `<slug>: P<n> <summary>`.
- Prefer text formats; binaries (screenshots, exports) only when curated and indexed from Markdown.
- Never commit secrets, signing keys, reference APKs, decompiled code or unredacted personal data;
  these paths are git-ignored and must not be force-added.
