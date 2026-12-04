"""Check that each pinned commit publishes the plugin under the listed name."""

import subprocess
from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, ValidationError

from marketplace.catalog import Catalog, repository_url
from marketplace.errors import MarketplaceError

# Codex reads the Claude manifest when a plugin has no Codex manifest of its own.
_REQUIRED = PurePosixPath(".claude-plugin/plugin.json")
_OPTIONAL = PurePosixPath(".codex-plugin/plugin.json")


class PublishedError(MarketplaceError):
    """A pinned commit cannot be fetched or does not publish a listed plugin."""


class _PluginManifest(BaseModel):
    name: str


def problems(catalog: Catalog, pins: Mapping[str, str], store: Path) -> list[str]:
    """Fetch every pinned commit into `store` and describe each mismatch found."""
    _git(store, "init", "--quiet", "--bare")
    for repository in catalog.repositories:
        # Maintenance outlives its fetch and rewrites the store's `shallow` file,
        # which fails whichever later fetch is using it.
        _git(
            store,
            "fetch",
            "--quiet",
            "--no-auto-maintenance",
            "--no-tags",
            "--depth=1",
            "--",
            repository_url(repository),
            pins[repository],
        )
    found = []
    for name, plugin in catalog.plugins.items():
        pin = pins[plugin.repository]
        directory = PurePosixPath(plugin.path or ".")
        for manifest in (_REQUIRED, _OPTIONAL):
            location = f"{pin}:{(directory / manifest).as_posix()}"
            contents = _blob(store, location)
            if contents is None:
                if manifest == _REQUIRED:
                    found.append(f"{name}: {plugin.repository} has no {location}")
                continue
            try:
                published = _PluginManifest.model_validate_json(contents).name
            except ValidationError:
                found.append(f"{name}: {plugin.repository} {location} is invalid")
                continue
            if published != name:
                found.append(
                    f"{name}: {plugin.repository} {location} names {published}"
                )
    return found


def _blob(store: Path, location: str) -> bytes | None:
    result = subprocess.run(
        ["git", "cat-file", "blob", location],
        cwd=store,
        capture_output=True,
        check=False,
    )
    return result.stdout if result.returncode == 0 else None


def _git(store: Path, *arguments: str) -> None:
    try:
        subprocess.run(
            ["git", *arguments],
            cwd=store,
            capture_output=True,
            check=True,
            timeout=120,
        )
    except subprocess.CalledProcessError as error:
        reason = error.stderr.decode("utf-8", "replace").strip()
        raise PublishedError(f"git {arguments[0]} failed: {reason}") from error
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PublishedError(f"git {arguments[0]} failed: {error}") from error
