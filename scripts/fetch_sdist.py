"""Fetch an official PyPI sdist and verify its SHA-256 digest."""

import argparse
import hashlib
from pathlib import Path

import httpx
from loguru import logger

from scripts.logging_setup import configure_logging


def fetch_sdist(
    name: str,
    version: str,
    dest_dir: Path,
    client: httpx.Client | None = None,
) -> Path:
    """Download the PyPI sdist for *name*==*version* into *dest_dir*.

    Verifies the downloaded bytes against PyPI's ``digests.sha256``.
    On mismatch the partial file is deleted and ``ValueError`` is raised.
    """
    owns_client = client is None
    if client is None:
        client = httpx.Client()
    try:
        metadata_url = f"https://pypi.org/pypi/{name}/{version}/json"
        response = client.get(metadata_url)
        response.raise_for_status()
        payload = response.json()
        sdist_entry = next(
            (
                entry
                for entry in payload.get("urls", [])
                if entry.get("packagetype") == "sdist"
            ),
            None,
        )
        if sdist_entry is None:
            raise ValueError(
                f"No sdist found for {name!r} version {version!r} on PyPI"
            )
        filename = Path(str(sdist_entry["filename"])).name
        download_url = str(sdist_entry["url"])
        expected_sha256 = str(sdist_entry["digests"]["sha256"]).lower()

        dest_dir.mkdir(parents=True, exist_ok=True)
        final_path = dest_dir / filename
        part_path = dest_dir / f"{filename}.part"
        hasher = hashlib.sha256()
        try:
            with client.stream("GET", download_url) as download:
                download.raise_for_status()
                with part_path.open("wb") as handle:
                    for chunk in download.iter_bytes():
                        hasher.update(chunk)
                        handle.write(chunk)
        except BaseException:
            part_path.unlink(missing_ok=True)
            raise

        actual_sha256 = hasher.hexdigest()
        if actual_sha256.lower() != expected_sha256:
            part_path.unlink(missing_ok=True)
            raise ValueError(
                f"SHA-256 mismatch for {filename}: "
                f"expected {expected_sha256}, got {actual_sha256}"
            )
        part_path.replace(final_path)
        logger.info("Fetched and verified {}", final_path)
        return final_path
    finally:
        if owns_client:
            client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a PyPI sdist.")
    parser.add_argument("--name", required=True, help="Package name")
    parser.add_argument("--version", required=True, help="Package version")
    parser.add_argument(
        "--dest",
        type=Path,
        default=Path("."),
        help="Destination directory (default: .)",
    )
    parser.add_argument(
        "--log-jsonl",
        type=Path,
        default=None,
        help="Optional JSONL log file path",
    )
    args = parser.parse_args()
    configure_logging(jsonl_path=args.log_jsonl)
    try:
        fetch_sdist(args.name, args.version, args.dest)
    except ValueError as exc:
        logger.error("{}", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
