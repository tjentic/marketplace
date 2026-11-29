import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from marketplace.catalog import FILE, Catalog

type WriteList = Callable[[str], Path]

HEADER = """
name = "tjentic"
display-name = "TJentic"
owner = "TJentic"
description = "Fixture"
"""

PLUGINS = """
[plugins.rust]
repository = "rust-standards"
match = ["Cargo.toml", "*.rs"]

[plugins.diesel]
repository = "rust-standards"
path = "plugins/diesel"
dependencies = ["rust"]

[plugins.python]
repository = "python-standards"
"""


@pytest.fixture
def write_list(tmp_path: Path) -> WriteList:
    """Write a plugin list with the fixture header and the given plugin tables."""

    def write(plugins: str) -> Path:
        path = tmp_path / FILE
        path.write_text(HEADER + plugins, encoding="utf-8")
        return path

    return write


@pytest.fixture
def project(write_list: WriteList) -> Path:
    """A repository root holding a small plugin list."""
    return write_list(PLUGINS).parent


@pytest.fixture
def catalog(project: Path) -> Catalog:
    return Catalog.read(project / FILE)


@pytest.fixture
def repository_root() -> Path:
    """This checkout, whose committed list and manifests the tests read."""
    return Path(__file__).resolve().parents[1]


type Publish = Callable[[str, dict[str, str]], str]


@pytest.fixture
def github(tmp_path: Path) -> Path:
    """A folder standing in for the organization on GitHub, one repository each."""
    path = tmp_path / "github"
    path.mkdir()
    return path


@pytest.fixture
def publish(github: Path) -> Publish:
    """Commit files to a publisher repository and return the new commit."""

    def git(repository: Path, *arguments: str) -> str:
        return subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "-c",
                "commit.gpgsign=false",
                *arguments,
            ],
            cwd=repository,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def commit(name: str, files: dict[str, str]) -> str:
        repository = github / f"{name}.git"
        if not repository.is_dir():
            repository.mkdir()
            git(repository, "init", "--quiet")
        for relative, text in files.items():
            (repository / relative).parent.mkdir(parents=True, exist_ok=True)
            (repository / relative).write_text(text, encoding="utf-8")
        git(repository, "add", "--all")
        git(repository, "commit", "--quiet", "--allow-empty", "--message", "Publish")
        return git(repository, "rev-parse", "HEAD")

    return commit
