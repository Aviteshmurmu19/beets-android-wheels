"""Generate a static PEP 503 simple repository index with SHA-256 hashes."""

import argparse
import hashlib
import html
import re
from collections import defaultdict
from pathlib import Path

from packaging.utils import parse_wheel_filename

from scripts.logging_setup import configure_logging


def normalize_name(name: str) -> str:
    """Return the PEP 503 normalized project name for *name*."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def generate_index(
    wheels_dir: Path, output_dir: Path, base_url: str = ""
) -> Path:
    """Generate PEP 503 index pages under *output_dir* for wheels in *wheels_dir*.

    Returns the path to the root ``index.html``.
    """
    grouped: dict[str, list[Path]] = defaultdict(list)
    for wheel in sorted(wheels_dir.glob("*.whl")):
        project_name = parse_wheel_filename(wheel.name)[0]
        grouped[normalize_name(project_name)].append(wheel)

    output_dir.mkdir(parents=True, exist_ok=True)
    base = base_url.rstrip("/")

    package_links: list[str] = []
    for package in sorted(grouped):
        escaped_package = html.escape(package, quote=True)
        package_links.append(
            f'<a href="{escaped_package}/">{escaped_package}</a><br/>'
        )
        package_dir = output_dir / package
        package_dir.mkdir(parents=True, exist_ok=True)
        file_links: list[str] = []
        for wheel in sorted(grouped[package], key=lambda p: p.name):
            sha256 = _sha256(wheel)
            if base:
                url = f"{base}/{wheel.name}#sha256={sha256}"
            else:
                url = f"{wheel.name}#sha256={sha256}"
            escaped_url = html.escape(url, quote=True)
            escaped_name = html.escape(wheel.name, quote=True)
            file_links.append(
                f'<a href="{escaped_url}">{escaped_name}</a><br/>'
            )
        escaped_title = html.escape(package, quote=True)
        package_html = (
            "<!DOCTYPE html>\n"
            "<html>\n"
            f"<head><title>Links for {escaped_title}</title></head>\n"
            "<body>\n"
            f"<h1>Links for {escaped_title}</h1>\n"
            + "\n".join(file_links)
            + ("\n" if file_links else "")
            + "</body>\n"
            "</html>\n"
        )
        (package_dir / "index.html").write_text(package_html, encoding="utf-8")

    root_html = (
        "<!DOCTYPE html>\n"
        "<html>\n"
        "<head><title>Simple Index</title></head>\n"
        "<body>\n"
        + "\n".join(package_links)
        + ("\n" if package_links else "")
        + "</body>\n"
        "</html>\n"
    )
    root_index = output_dir / "index.html"
    root_index.write_text(root_html, encoding="utf-8")
    return root_index


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a static PEP 503 simple index."
    )
    parser.add_argument(
        "--wheels-dir",
        type=Path,
        required=True,
        help="Directory containing .whl files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Directory to write index.html files into",
    )
    parser.add_argument(
        "--base-url",
        default="",
        help="Base URL prepended to wheel filenames (default: none)",
    )
    args = parser.parse_args()
    configure_logging()
    generate_index(args.wheels_dir, args.output_dir, args.base_url)


if __name__ == "__main__":
    main()
