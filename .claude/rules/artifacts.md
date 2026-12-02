# Rule: All phase outputs are version-controlled artifacts

- Every phase output is a file under `products/<product>/` following
  `foundation/standards/artifact-conventions.md`. Information that exists only in chat does not count.
- Prefer text formats (Markdown, JSON, YAML, CSV, XML). Binary artifacts (PNG screenshots, Figma
  exports) are allowed when curated, reasonably sized and referenced from a Markdown index.
- Commit after each meaningful step with message `<product>: P<n> <summary>`.
- Never commit: secrets, signing keys, raw reference APKs, decompiled reference sources, or personal
  data captured from a device. These paths are git-ignored; do not force-add them.
