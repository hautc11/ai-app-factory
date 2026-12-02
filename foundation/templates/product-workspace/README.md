# Product workspace template

Start a product (P0):
```bash
cp -R foundation/templates/product-workspace products/<slug>
```
Replace the `<slug>`, `<New Product Name>` and `YYYY-MM-DD` placeholders, delete this README, then run
`.venv/bin/python tools/validation/factory.py check products/<slug>`.

Layout, formats and ownership: `foundation/standards/artifact-standard.md`.
Created later (not in the template): `app/` (P5, from `foundation/android-starter`), and the git-ignored
`reference-app/` and `private-evidence/` folders.
