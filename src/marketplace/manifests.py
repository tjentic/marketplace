"""Write and check both host manifests from the plugin list and the recorded pins."""

from collections.abc import Callable, Mapping
from pathlib import Path, PurePosixPath
from typing import Protocol

import marketplace.pins
from marketplace.catalog import Catalog, repository_url
from marketplace.hosts import claude, codex


class Manifest(Protocol):
    PATH: PurePosixPath

    def render(self, catalog: Catalog, pins: Mapping[str, str]) -> str: ...


MANIFESTS: tuple[Manifest, ...] = (claude, codex)


def recorded(root: Path) -> dict[str, str]:
    """The pins both manifests agree on, keyed by repository."""
    return marketplace.pins.recorded(root / manifest.PATH for manifest in MANIFESTS)


def generate(
    root: Path, catalog: Catalog, resolve: Callable[[str], str]
) -> list[PurePosixPath]:
    """Rewrite both manifests, keeping each recorded pin and resolving new ones."""
    current = recorded(root)
    chosen = {
        repository: current.get(repository) or resolve(repository_url(repository))
        for repository in catalog.repositories
    }
    written = []
    for manifest in MANIFESTS:
        path = root / manifest.PATH
        body = manifest.render(catalog, chosen).encode("utf-8")
        if not path.is_file() or path.read_bytes() != body:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            written.append(manifest.PATH)
    return written


def pinned(root: Path, catalog: Catalog) -> dict[str, str]:
    """The recorded pins, requiring one for every listed repository."""
    current = recorded(root)
    if missing := [name for name in catalog.repositories if name not in current]:
        raise marketplace.pins.PinError(
            f"No pin for {', '.join(missing)}. Run: uv run marketplace generate"
        )
    return current


def stale(root: Path, catalog: Catalog) -> list[PurePosixPath]:
    """The manifests that differ from what the list and their pins produce."""
    current = pinned(root, catalog)
    return [
        manifest.PATH
        for manifest in MANIFESTS
        if not (root / manifest.PATH).is_file()
        or (root / manifest.PATH).read_bytes()
        != manifest.render(catalog, current).encode("utf-8")
    ]
