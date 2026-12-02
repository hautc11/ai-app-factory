# Safety

- Use only the dedicated test devices/emulators named in `00-intake/product-brief.md`, and dedicated
  test accounts and synthetic test data. Never enter real personal, financial or credential data.
- **Destructive operations require explicit human authorization in chat for that specific action**, e.g.:
  uninstalling apps, clearing app data, wiping/factory-resetting devices or emulators, deleting files
  outside the current task's outputs, dropping databases, `git reset --hard`, force-push, history rewrite,
  deleting branches or remote content. Authorization does not carry over to later actions.
- Prefer reversible alternatives (move to trash, new branch, backup first).
- Never print or expose secrets; keep them in environment variables or git-ignored files
  (what must not be committed: `artifacts-and-context.md`).
