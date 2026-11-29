"""The Claude Code marketplace manifest."""

import json
from collections.abc import Mapping
from pathlib import PurePosixPath

from marketplace.catalog import Catalog

PATH = PurePosixPath(".claude-plugin/marketplace.json")


def render(catalog: Catalog, pins: Mapping[str, str]) -> str:
    plugins: list[dict[str, object]] = []
    for name, plugin in catalog.plugins.items():
        entry: dict[str, object] = {
            "name": name,
            "source": plugin.source(pins[plugin.repository]),
        }
        if plugin.dependencies:
            entry["dependencies"] = list(plugin.dependencies)
        plugins.append(entry)
    manifest = {
        "name": catalog.name,
        "description": catalog.description,
        "owner": {"name": catalog.owner},
        "plugins": plugins,
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
