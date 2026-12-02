# Templates

- [`product-workspace/`](product-workspace) — the complete product workspace. Every phase output
  declared in `foundation/workflows/workflow.yaml` has its template here at the same relative path.
  - YAML/JSON files: machine-readable artifacts, validated by `foundation/schemas/`.
  - Markdown files: human-review artifacts, with frontmatter and a self-review section.
  - `gates/_template.md`, `changes/_template.md`: gate approval record and change request.

`factory.py check-foundation` verifies that every declared output has a template.
