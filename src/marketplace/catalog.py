"""The list of every plugin the organization publishes, read from `plugins.toml`."""

import graphlib
import tomllib
from pathlib import Path, PurePosixPath
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from marketplace.errors import MarketplaceError

FILE = "plugins.toml"
ORGANIZATION = "tjentic"

type Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]*$")]
type Text = Annotated[str, StringConstraints(min_length=1)]


_GITHUB = f"https://github.com/{ORGANIZATION}/"


def repository_url(repository: str) -> str:
    return f"{_GITHUB}{repository}.git"


def repository_of(url: str) -> str | None:
    """The organization repository a clone URL names, or None for another URL."""
    if url.startswith(_GITHUB) and url.endswith(".git"):
        return url.removeprefix(_GITHUB).removesuffix(".git")
    return None


class CatalogError(MarketplaceError):
    """The plugin list cannot be read or breaks one of its rules."""


class Plugin(BaseModel):
    """Where one plugin is published, what it needs and which files select it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    repository: Name
    path: str = ""
    dependencies: tuple[Name, ...] = ()
    match: tuple[Text, ...] = ()

    @field_validator("path")
    @classmethod
    def _relative(cls, path: str) -> str:
        relative = PurePosixPath(path)
        if path and (
            "\\" in path
            or relative.is_absolute()
            or relative.as_posix() != path
            or ".." in relative.parts
        ):
            raise ValueError("expected a normalized path inside the repository")
        return path

    @property
    def url(self) -> str:
        return repository_url(self.repository)

    def source(self, pin: str) -> dict[str, str]:
        """The plugin source both hosts install, pinned to one commit."""
        if self.path:
            return {
                "source": "git-subdir",
                "url": self.url,
                "path": self.path,
                "sha": pin,
            }
        return {"source": "url", "url": self.url, "sha": pin}


class Catalog(BaseModel):
    """The marketplace's identity and every plugin in it, in listed order."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: Name
    display_name: Text = Field(alias="display-name")
    owner: Text
    description: Text
    plugins: dict[Name, Plugin] = Field(min_length=1)

    @model_validator(mode="after")
    def _dependencies(self) -> Self:
        graph = {name: plugin.dependencies for name, plugin in self.plugins.items()}
        for name, needs in graph.items():
            if unknown := set(needs).difference(graph):
                raise ValueError(
                    f"{name} depends on unknown {', '.join(sorted(unknown))}"
                )
        try:
            graphlib.TopologicalSorter(graph).prepare()
        except graphlib.CycleError as error:
            raise ValueError(
                "dependencies form a cycle: " + " -> ".join(error.args[1])
            ) from error
        return self

    @property
    def repositories(self) -> list[str]:
        return sorted({plugin.repository for plugin in self.plugins.values()})

    @classmethod
    def read(cls, path: Path) -> Self:
        try:
            return cls.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
        except (OSError, tomllib.TOMLDecodeError, ValidationError) as error:
            raise CatalogError(f"{path}: {error}") from error
