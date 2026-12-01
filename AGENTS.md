# marketplace

The one plugin marketplace for every tjentic standards repository. Read the
[README](README.md) for how the parts fit together.

- [`plugins.toml`](plugins.toml) is the only file a person edits. Both manifests,
  `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`, are
  generated from it with `uv run --locked marketplace generate`. Commit the list and
  both manifests together. [Add or change a plugin](docs/add-a-plugin/README.md)
- Never change a pin by hand. Renovate moves each repository's commit in both
  manifests when its publisher merges. [How pins move](docs/pins/README.md)
- The command is a Python package (`src/marketplace/`) that follows the selected
  python-standards conventions. Use Python 3.14 and uv.

Run these checks before a pull request leaves draft. `marketplace verify` and
`claude plugin validate .` need network access and the Claude Code CLI.

```sh
uv sync --locked
uv run --locked ruff format --check
uv run --locked ruff check
uv run --locked mypy
uv run --locked pytest
uv run --locked marketplace check
uv run --locked marketplace verify
claude plugin validate .
```

## Merging

Until TJentic merges pull requests itself, agents merge their own once the required checks pass: merge the exact head that passed (`gh pr merge <number> --merge --match-head-commit <sha>`), and delete the branch only after the pull request shows `MERGED`. The grant itself is `merge = "agents"` in `.tjentic/config.toml`. Remove this section once TJentic reads that file. Source: Tommy, 2026-12-01.
