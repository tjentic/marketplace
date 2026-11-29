import json

from marketplace.catalog import Catalog
from marketplace.hosts import claude

PINS = {"rust-standards": "a" * 40, "python-standards": "b" * 40}


def test_render_names_the_marketplace_and_its_owner(catalog: Catalog) -> None:
    manifest = json.loads(claude.render(catalog, PINS))

    assert manifest["name"] == "tjentic"
    assert manifest["owner"] == {"name": "TJentic"}
    assert manifest["description"] == "Fixture"


def test_render_lists_dependencies_for_claude_to_install(catalog: Catalog) -> None:
    plugins = json.loads(claude.render(catalog, PINS))["plugins"]

    assert plugins[1] == {
        "name": "diesel",
        "source": catalog.plugins["diesel"].source("a" * 40),
        "dependencies": ["rust"],
    }
    assert "dependencies" not in plugins[0]
