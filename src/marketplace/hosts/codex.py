"""The Codex marketplace manifest.

Codex installs no dependencies, so a project selects each plugin a plugin needs.
"""

import json
from collections.abc import Mapping
from pathlib import PurePosixPath

from marketplace.catalog import Catalog

PATH = PurePosixPath(".agents/plugins/marketplace.json")


def render(catalog: Catalog, pins: Mapping[str, str]) -> str:
    manifest = {
        "name": catalog.name,
        "interface": {"displayName": catalog.display_name},
        "plugins": [
            {
                "name": name,
                "source": plugin.source(pins[plugin.repository]),
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }
            for name, plugin in catalog.plugins.items()
        ],
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
