import sys
from pathlib import Path

import pytest

from marketplace.catalog import FILE, Catalog
from marketplace.cli import main
from marketplace.manifests import generate


def run(monkeypatch: pytest.MonkeyPatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["marketplace", *arguments])
    return main()


def test_check_passes_for_the_committed_repository(
    repository_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(monkeypatch, "--root", str(repository_root), "check") == 0
    assert capsys.readouterr().out == f"Both manifests match {FILE}\n"


def test_check_names_each_stale_manifest_and_the_fix(
    project: Path,
    catalog: Catalog,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    generate(project, catalog, lambda url: "a" * 40)
    with (project / FILE).open("a", encoding="utf-8") as plugins:
        plugins.write('[plugins.sqlx]\nrepository = "rust-standards"\n')

    assert run(monkeypatch, "--root", str(project), "check") == 1
    assert capsys.readouterr().err.splitlines() == [
        f".claude-plugin/marketplace.json differs from {FILE}",
        f".agents/plugins/marketplace.json differs from {FILE}",
        "Run: uv run marketplace generate",
    ]


def test_an_invalid_list_prints_one_message_and_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / FILE).write_text("name = 1\n", encoding="utf-8")

    assert run(monkeypatch, "--root", str(tmp_path), "check") == 1
    assert capsys.readouterr().err.startswith(f"{tmp_path / FILE}: ")
