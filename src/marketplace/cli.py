"""Generate and check the tjentic plugin marketplace from its plugin list."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from marketplace import manifests, pins, published
from marketplace.catalog import FILE, Catalog
from marketplace.errors import MarketplaceError


def _generate(root: Path, catalog: Catalog) -> int:
    for path in manifests.generate(root, catalog, pins.head):
        print(f"Wrote {path}")
    return 0


def _check(root: Path, catalog: Catalog) -> int:
    if outdated := manifests.stale(root, catalog):
        for path in outdated:
            print(f"{path} differs from {FILE}", file=sys.stderr)
        print("Run: uv run marketplace generate", file=sys.stderr)
        return 1
    print(f"Both manifests match {FILE}")
    return 0


def _verify(root: Path, catalog: Catalog) -> int:
    pinned = manifests.pinned(root, catalog)
    with TemporaryDirectory(ignore_cleanup_errors=True) as store:
        found = published.problems(catalog, pinned, Path(store))
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    print(f"Every pinned commit publishes the plugins in {FILE}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="marketplace", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(), help="repository root")
    commands = parser.add_subparsers(required=True)
    for name, run, summary in (
        (
            "generate",
            _generate,
            "write both manifests, pinning a new repository to its head",
        ),
        ("check", _check, f"fail when {FILE} and the manifests disagree"),
        ("verify", _verify, "check each pinned commit publishes the listed names"),
    ):
        commands.add_parser(name, help=summary).set_defaults(run=run)
    arguments = parser.parse_args()
    root: Path = arguments.root
    try:
        status: int = arguments.run(root, Catalog.read(root / FILE))
    except MarketplaceError as error:
        print(error, file=sys.stderr)
        return 1
    return status
