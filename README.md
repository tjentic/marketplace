# marketplace

The one plugin marketplace for every tjentic standards repository: install any of
its plugins as `<plugin>@tjentic`, at the commit this repository pins.

```mermaid
flowchart TB
    Maintainer[Maintainer]:::outside -->|1 lists a plugin| List
    subgraph Repo[marketplace]
        List[plugins.toml]:::inside -->|2 generates| Manifests[Claude and Codex manifests]:::inside
        CI[CI checks]:::inside -->|3 compares| Manifests
    end
    Renovate[Mend Renovate]:::outside -->|4 moves each pin| Manifests
    CI -->|5 fetches each pinned commit| Publishers[Publisher repositories]:::outside
    Clients[Claude Code and Codex]:::outside -->|6 read| Manifests
    Clients -->|7 install the pinned plugin| Publishers
    classDef inside fill:#1F6FEB,stroke:#0B3D91,color:#FFFFFF
    classDef outside fill:#F2CC60,stroke:#9A6700,color:#1F2328
```

| # | What moves |
| --- | --- |
| 1 | A maintainer adds or changes a plugin in [`plugins.toml`](plugins.toml): its repository, its folder, the plugins it needs and the files that select it. |
| 2 | `marketplace generate` writes [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) for Claude Code and [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json) for Codex. A new repository is pinned to its current head. |
| 3 | `marketplace check` fails when either manifest differs from what the list and the pins produce. |
| 4 | When a publisher merges, Renovate moves that repository's commit in both manifests in one pull request on its next run, about every four hours. Renovate merges the pull request itself once the checks pass, as the [`renovate-config`](https://github.com/tjentic/renovate-config) preset sets for the pin group. |
| 5 | `marketplace verify` fetches each pinned commit and fails if it doesn't publish the plugin under the listed name. |
| 6 | Claude Code and Codex read the manifest written for them. |
| 7 | Each client installs a plugin from its publisher at the pinned commit. |

## Install a plugin

Add the marketplace once, then install the plugins you need by name.

```sh
claude plugin marketplace add tjentic/marketplace
claude plugin install rust@tjentic
```

```sh
codex plugin marketplace add tjentic/marketplace
codex plugin add rust@tjentic
```

Claude Code also installs the plugins a plugin needs, so `diesel@tjentic` brings
`rust@tjentic`. Codex does not: add each one yourself.

[Add or change a plugin](docs/add-a-plugin/README.md) ·
[How pins move](docs/pins/README.md)
