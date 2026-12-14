# pstack Devin port rules

- Preserve the original MIT license and attribution.
- Treat `https://github.com/cursor/plugins/tree/main/pstack` as upstream, ported via `pstack-codex`.
- Keep frontmatter to `name` and `description`.
- Do not introduce Cursor-only or Codex-only paths, tools, model slugs, or agent types.
- Route pstack roles through the GPT-6.3 Astra profiles in `agents/`. Use the matching `-readonly` profile for read-only work. Never substitute another model.
- Keep external writes inside the user's explicit scope.
- Run `./scripts/audit.py` before publishing changes. For audit, installer, or plan-checker changes, also run `python3 -m unittest discover -s tests -v`.
- Update `UPSTREAM_COMMIT` only after the corresponding upstream changes have been reviewed and ported.
