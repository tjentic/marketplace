from collections.abc import Callable
from pathlib import Path

import pytest

from marketplace.catalog import FILE, Catalog, CatalogError


def test_read_keeps_listed_order_and_selection_rules(catalog: Catalog) -> None:
    assert list(catalog.plugins) == ["rust", "diesel", "python"]
    assert catalog.plugins["rust"].match == ("Cargo.toml", "*.rs")
    assert catalog.plugins["diesel"].dependencies == ("rust",)
    assert catalog.repositories == ["python-standards", "rust-standards"]


def test_read_accepts_the_committed_list(repository_root: Path) -> None:
    catalog = Catalog.read(repository_root / FILE)

    assert catalog.name == "tjentic"
    assert {"agent", "python", "rust", "diesel", "learning", "template"} <= set(
        catalog.plugins
    )


def test_source_pins_a_root_plugin_by_url(catalog: Catalog) -> None:
    assert catalog.plugins["rust"].source("a" * 40) == {
        "source": "url",
        "url": "https://github.com/tjentic/rust-standards.git",
        "sha": "a" * 40,
    }


def test_source_pins_a_nested_plugin_by_subdirectory(catalog: Catalog) -> None:
    assert catalog.plugins["diesel"].source("a" * 40) == {
        "source": "git-subdir",
        "url": "https://github.com/tjentic/rust-standards.git",
        "path": "plugins/diesel",
        "sha": "a" * 40,
    }


@pytest.mark.parametrize(
    ("plugins", "reason"),
    [
        ('[plugins.a]\nrepository = "r"\nsha = "x"\n', "Extra inputs"),
        ('[plugins.A]\nrepository = "r"\n', "pattern"),
        ('[plugins.a]\nrepository = "../r"\n', "pattern"),
        ('[plugins.a]\nrepository = "r"\npath = "../b"\n', "normalized path"),
        ('[plugins.a]\nrepository = "r"\npath = "/b"\n', "normalized path"),
        ('[plugins.a]\nrepository = "r"\npath = "b\\\\c"\n', "normalized path"),
        ('[plugins.a]\nrepository = "r"\npath = "b/"\n', "normalized path"),
        ('[plugins.a]\nrepository = "r"\nmatch = [""]\n', "at least 1 character"),
        ('[plugins.a]\nrepository = "r"\ndependencies = ["b"]\n', "unknown b"),
        ('[plugins.a]\nrepository = "r"\ndependencies = ["a"]\n', "cycle"),
        (
            '[plugins.a]\nrepository = "r"\ndependencies = ["b"]\n'
            '[plugins.b]\nrepository = "r"\ndependencies = ["a"]\n',
            "cycle",
        ),
        ("plugins = {}\n", "at least 1 item"),
        ("[plugins.a\n", "Expected"),
    ],
)
def test_read_rejects_a_list_that_breaks_a_rule(
    write_list: Callable[[str], Path], plugins: str, reason: str
) -> None:
    with pytest.raises(CatalogError, match=reason):
        Catalog.read(write_list(plugins))


def test_read_reports_a_missing_list(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match=FILE):
        Catalog.read(tmp_path / FILE)
