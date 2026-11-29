import json
from collections.abc import Callable
from pathlib import Path

import pytest

from marketplace.pins import PinError, head, recorded, require

RUST = "https://github.com/tjentic/rust-standards.git"


def manifest(path: Path, *sources: dict[str, str]) -> Path:
    plugins = [
        {"name": f"p{index}", "source": source} for index, source in enumerate(sources)
    ]
    path.write_text(json.dumps({"plugins": plugins}), encoding="utf-8")
    return path


def test_recorded_maps_each_repository_to_its_pin(tmp_path: Path) -> None:
    first = manifest(
        tmp_path / "a.json",
        {"source": "url", "url": RUST, "sha": "a" * 40},
        {"source": "git-subdir", "url": RUST, "path": "plugins/x", "sha": "a" * 40},
    )
    second = manifest(tmp_path / "b.json", {"url": RUST, "sha": "a" * 40})

    assert recorded([first, second, tmp_path / "missing.json"]) == {
        "rust-standards": "a" * 40
    }


def test_recorded_rejects_two_pins_for_one_repository(tmp_path: Path) -> None:
    first = manifest(tmp_path / "a.json", {"url": RUST, "sha": "a" * 40})
    second = manifest(tmp_path / "b.json", {"url": RUST, "sha": "b" * 40})

    with pytest.raises(PinError, match="pinned to both"):
        recorded([first, second])


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        ({"url": "https://github.com/other/rust.git", "sha": "a" * 40}, "not a"),
        ({"url": RUST, "sha": "main"}, "pattern"),
        ({"url": RUST, "sha": "A" * 40}, "pattern"),
        ({"url": RUST}, "sha"),
    ],
)
def test_recorded_rejects_a_source_that_is_not_a_pin(
    tmp_path: Path, source: dict[str, str], reason: str
) -> None:
    with pytest.raises(PinError, match=reason):
        recorded([manifest(tmp_path / "a.json", source)])


def test_head_reads_the_default_branch_commit(
    github: Path, publish: Callable[[str, dict[str, str]], str]
) -> None:
    commit = publish("rust-standards", {})

    assert head((github / "rust-standards.git").as_uri()) == commit


def test_head_reports_an_unreachable_repository(tmp_path: Path) -> None:
    with pytest.raises(PinError, match="Cannot read the head"):
        head((tmp_path / "missing").as_uri())


def test_require_keeps_only_the_listed_repositories() -> None:
    pins = {"rust-standards": "a" * 40, "old-standards": "b" * 40}

    assert require(pins, ["rust-standards"]) == {"rust-standards": "a" * 40}


def test_require_names_each_repository_without_a_pin() -> None:
    with pytest.raises(PinError, match="No pin for dev-standards, python-standards"):
        require({}, ["dev-standards", "python-standards"])
