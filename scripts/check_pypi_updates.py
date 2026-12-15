"""Query PyPI for newer releases and official Android wheel availability."""

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

import httpx
from loguru import logger
from packaging.version import Version

try:
    from scripts.logging_setup import configure_logging
    from scripts.manifest import load_manifest
except ImportError:  # Executed as ``python scripts/check_pypi_updates.py``.
    from logging_setup import configure_logging  # type: ignore[no-redef]
    from manifest import load_manifest  # type: ignore[no-redef]

_PYPI_URL = "https://pypi.org/pypi/{name}/json"
_SECTION_RE = re.compile(r"\[\s*packages\.([^\]]+?)\s*\]")
_VERSION_RE = re.compile(r"^(\s*version\s*=\s*)(\"[^\"]*\"|'[^']*')(.*)$")


@dataclass(frozen=True)
class UpdateCandidate:
    name: str
    current_version: str
    latest_version: str
    upstream_android_available: bool


def _has_upstream_android_wheel(urls: object) -> bool:
    if not isinstance(urls, list):
        return False
    for entry in urls:
        if not isinstance(entry, dict):
            continue
        filename = str(entry.get("filename", ""))
        if "android_" in filename and "arm64_v8a" in filename:
            return True
    return False


def _check_updates_with_client(
    manifest_path: Path, client: httpx.Client
) -> list[UpdateCandidate]:
    candidates: list[UpdateCandidate] = []
    for spec in sorted(load_manifest(manifest_path), key=lambda s: s.name):
        response = client.get(_PYPI_URL.format(name=spec.name))
        response.raise_for_status()
        payload = response.json()
        latest_version = str(payload["info"]["version"])
        if Version(latest_version) > Version(spec.version):
            candidates.append(
                UpdateCandidate(
                    name=spec.name,
                    current_version=spec.version,
                    latest_version=latest_version,
                    upstream_android_available=_has_upstream_android_wheel(
                        payload.get("urls", [])
                    ),
                )
            )
    return candidates


def check_updates(
    manifest_path: Path, client: httpx.Client | None = None
) -> list[UpdateCandidate]:
    """Return newer PyPI releases for packages in *manifest_path*."""
    if client is not None:
        return _check_updates_with_client(manifest_path, client)
    with httpx.Client(timeout=30.0) as owned_client:
        return _check_updates_with_client(manifest_path, owned_client)


def apply_updates(
    manifest_path: Path, updates: list[UpdateCandidate]
) -> list[UpdateCandidate]:
    """Bump versions in *manifest_path* for candidates without upstream wheels."""
    applicable = {
        update.name: update
        for update in updates
        if not update.upstream_android_available
    }
    if not applicable:
        return []
    applied: list[UpdateCandidate] = []
    current_package: str | None = None
    lines = manifest_path.read_text().splitlines()
    for index, line in enumerate(lines):
        section = _SECTION_RE.search(line)
        if section:
            current_package = section.group(1).strip().strip("\"'")
            continue
        if current_package is None or current_package not in applicable:
            continue
        match = _VERSION_RE.match(line)
        if match:
            update = applicable[current_package]
            lines[index] = f'{match.group(1)}"{update.latest_version}"{match.group(3)}'
            applied.append(update)
            del applicable[current_package]
    manifest_path.write_text("\n".join(lines) + "\n")
    return applied


def main(argv: list[str] | None = None, client: httpx.Client | None = None) -> int:
    configure_logging()
    parser = argparse.ArgumentParser(description="Check PyPI for package updates.")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("packages.toml"),
        help="Path to packages.toml (default: packages.toml)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Update packages.toml in place for candidates without upstream Android wheels",
    )
    args = parser.parse_args(argv)
    updates = check_updates(args.manifest, client=client)
    for update in updates:
        if update.upstream_android_available:
            logger.warning(
                "{} {} available upstream with official Android wheels; skipping",
                update.name,
                update.latest_version,
            )
        else:
            logger.info(
                "{} {} -> {}",
                update.name,
                update.current_version,
                update.latest_version,
            )
    if args.apply:
        for update in apply_updates(args.manifest, updates):
            logger.info("Updated {} to {}", update.name, update.latest_version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
