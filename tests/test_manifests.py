import re
from collections.abc import Callable
from pathlib import Path

import pytest

from marketplace.catalog import Catalog
from marketplace.manifests import MANIFESTS, generate, pinned, stale
from marketplace.pins import PinError

RUST = "https://github.com/tjentic/rust-standards.git"

# The first match string of the "url or git-subdir source" manager in
# tjentic/renovate-config default.json at fe3ced0, in Python's group syntax.
# Its second string matches the same pairs with `sha` before `url`.
RENOVATE = re.compile(
    r'"url":\s*"(?P<packageName>https://[^"]+)"[^{}]*?'
    r'"sha":\s*"(?P<currentDigest>[0-9a-f]{40})"'
)


class Resolver:
    """Stands in for `git ls-remote`, recording which repositories it was asked for."""

    def __init__(self, heads: dict[str, str]) -> None:
        self.heads = heads
        self.asked: list[str] = []

    def __call__(self, url: str) -> str:
        self.asked.append(url)
        return self.heads[url]


def renovate(path: Path, url: str, digest: str) -> None:
    """Move one repository's pins in one file, as Renovate's regex manager does."""

    def move(found: re.Match[str]) -> str:
        if found["packageName"] != url:
            return found[0]
        start, end = found.span("currentDigest")
        offset = found.start()
        return found[0][: start - offset] + digest + found[0][end - offset :]

    path.write_text(
        RENOVATE.sub(move, path.read_text(encoding="utf-8")),
        encoding="utf-8",
        newline="\n",
    )


@pytest.fixture
def generated(project: Path, catalog: Catalog) -> Path:
    heads = {
        RUST: "a" * 40,
        "https://github.com/tjentic/python-standards.git": "b" * 40,
    }
    generate(project, catalog, Resolver(heads))
    return project


def test_generate_writes_both_manifests_that_then_check_clean(
    generated: Path, catalog: Catalog
) -> None:
    assert all((generated / manifest.PATH).is_file() for manifest in MANIFESTS)
    assert stale(generated, catalog) == []


def test_generate_keeps_recorded_pins_and_resolves_only_new_repositories(
    generated: Path, write_list: Callable[[str], Path]
) -> None:
    renovate(generated / MANIFESTS[0].PATH, RUST, "c" * 40)
    renovate(generated / MANIFESTS[1].PATH, RUST, "c" * 40)
    catalog = Catalog.read(
        write_list(
            '[plugins.rust]\nrepository = "rust-standards"\n'
            '[plugins.dev]\nrepository = "dev-standards"\n'
        )
    )
    heads = Resolver({"https://github.com/tjentic/dev-standards.git": "d" * 40})

    written = generate(generated, catalog, heads)

    assert written == [manifest.PATH for manifest in MANIFESTS]
    assert heads.asked == ["https://github.com/tjentic/dev-standards.git"]
    assert pinned(generated, catalog) == {
        "rust-standards": "c" * 40,
        "dev-standards": "d" * 40,
    }


def test_renovate_matches_every_pin_in_both_manifests(
    generated: Path, catalog: Catalog
) -> None:
    for manifest in MANIFESTS:
        text = (generated / manifest.PATH).read_text(encoding="utf-8")
        assert len(RENOVATE.findall(text)) == len(catalog.plugins)
        assert len(RENOVATE.findall(text)) == text.count('"sha"')


def test_one_publisher_merge_moves_every_pin_and_checks_clean(
    generated: Path, catalog: Catalog
) -> None:
    for manifest in MANIFESTS:
        renovate(generated / manifest.PATH, RUST, "c" * 40)

    assert stale(generated, catalog) == []
    assert pinned(generated, catalog)["rust-standards"] == "c" * 40


def test_check_fails_when_only_one_manifest_moves(
    generated: Path, catalog: Catalog
) -> None:
    renovate(generated / MANIFESTS[1].PATH, RUST, "c" * 40)

    with pytest.raises(PinError, match="pinned to both"):
        stale(generated, catalog)


def test_check_fails_when_the_list_changes_without_the_manifests(
    generated: Path, write_list: Callable[[str], Path]
) -> None:
    catalog = Catalog.read(
        write_list(
            '[plugins.rust]\nrepository = "rust-standards"\n'
            '[plugins.python]\nrepository = "python-standards"\n'
        )
    )

    assert stale(generated, catalog) == [manifest.PATH for manifest in MANIFESTS]


def test_check_fails_when_a_manifest_is_edited_by_hand(
    generated: Path, catalog: Catalog
) -> None:
    path = generated / MANIFESTS[0].PATH
    path.write_text(
        path.read_text(encoding="utf-8").replace('"rust"', '"rusty"', 1),
        encoding="utf-8",
        newline="\n",
    )

    assert stale(generated, catalog) == [MANIFESTS[0].PATH]


def test_check_requires_a_pin_for_every_listed_repository(
    project: Path, catalog: Catalog
) -> None:
    with pytest.raises(PinError, match="No pin for python-standards, rust-standards"):
        stale(project, catalog)


def test_the_committed_manifests_match_the_committed_list(
    repository_root: Path,
) -> None:
    catalog = Catalog.read(repository_root / "plugins.toml")

    assert stale(repository_root, catalog) == []
