"""The commit each publisher repository is pinned to in the host manifests."""

import re
import subprocess
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, StringConstraints, ValidationError

from marketplace.catalog import ORGANIZATION, repository_of
from marketplace.errors import MarketplaceError

type Sha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}$")]


class PinError(MarketplaceError):
    """A manifest records a pin that is missing, malformed or contradicts another."""


class _Source(BaseModel):
    url: str
    sha: Sha


class _Entry(BaseModel):
    source: _Source


class _Manifest(BaseModel):
    plugins: list[_Entry]


def recorded(paths: Iterable[Path]) -> dict[str, str]:
    """Map each repository to the one commit every existing manifest pins it to."""
    pins: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            continue
        try:
            manifest = _Manifest.model_validate_json(path.read_bytes())
        except ValidationError as error:
            raise PinError(f"{path}: {error}") from error
        for entry in manifest.plugins:
            url = entry.source.url
            if (repository := repository_of(url)) is None:
                raise PinError(f"{path}: {url} is not a {ORGANIZATION} repository")
            if pins.setdefault(repository, entry.source.sha) != entry.source.sha:
                raise PinError(
                    f"{path}: {repository} is pinned to both "
                    f"{pins[repository]} and {entry.source.sha}"
                )
    return pins


def require(pins: Mapping[str, str], repositories: Iterable[str]) -> dict[str, str]:
    """The pins of the given repositories, failing when one has none."""
    wanted = list(repositories)
    if missing := [name for name in wanted if name not in pins]:
        raise PinError(
            f"No pin for {', '.join(missing)}. Run: uv run marketplace generate"
        )
    return {name: pins[name] for name in wanted}


def head(url: str) -> str:
    """The commit at the head of a repository's default branch."""
    try:
        listing = subprocess.run(
            ["git", "ls-remote", "--", url, "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise PinError(f"Cannot read the head of {url}") from error
    if not (found := re.match(r"([0-9a-f]{40})\tHEAD$", listing, re.MULTILINE)):
        raise PinError(f"{url} has no default branch head")
    return found.group(1)
