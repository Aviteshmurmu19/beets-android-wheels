"""Build and verify pure-Python shim and sdist wheels declared in shims.toml."""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from dataclasses import asdict
from pathlib import Path

from loguru import logger

from scripts.fetch_sdist import fetch_sdist
from scripts.logging_setup import configure_logging
from scripts.verify_wheel import verify_wheel


def _run_command(command: list[str], env: dict[str, str] | None = None) -> None:
    logger.info("Running: {}", " ".join(command))
    completed = subprocess.run(
        command,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(
            f"Command failed with exit code {completed.returncode}: "
            f"{' '.join(command)}" + (f"\n{detail}" if detail else "")
        )


def _pip_command() -> list[str]:
    if importlib.util.find_spec("pip") is not None:
        return [sys.executable, "-m", "pip"]
    return ["pip"]


def _project_wheel_prefix(pkg_dir: Path) -> str:
    with (pkg_dir / "pyproject.toml").open("rb") as handle:
        project = tomllib.load(handle).get("project", {})
    name = re.sub(r"[-_.]+", "_", str(project["name"])).lower()
    version = str(project["version"])
    return f"{name}-{version}-"


def build_local_shim(pkg_dir: Path, out_dir: Path) -> Path:
    """Build the local shim package at *pkg_dir* into *out_dir* and return the wheel."""
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = _project_wheel_prefix(pkg_dir)
    _run_command(
        ["uv", "build", "--wheel", "--out-dir", str(out_dir), str(pkg_dir)]
    )
    matches = sorted(
        wheel
        for wheel in out_dir.glob("*.whl")
        if wheel.name.lower().startswith(prefix)
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one wheel matching {prefix!r} in {out_dir}, "
            f"found {[wheel.name for wheel in matches]}"
        )
    logger.info("Built local shim wheel {}", matches[0])
    return matches[0]


def _extract_sdist(sdist_path: Path, work_dir: Path) -> Path:
    extract_dir = work_dir / f"extract-{sdist_path.name}"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(sdist_path, "r:*") as archive:
        archive.extractall(extract_dir, filter="data")
    candidates = [path for path in sorted(extract_dir.iterdir()) if path.is_dir()]
    if len(candidates) == 1 and not (extract_dir / "pyproject.toml").exists():
        return candidates[0]
    return extract_dir


def build_pure_sdist_wheel(
    name: str,
    version: str,
    out_dir: Path,
    env_overrides: dict[str, str],
    work_dir: Path,
) -> Path:
    """Fetch a SHA-256-verified sdist, build a pure wheel, and verify it."""
    sdist_path = fetch_sdist(name, version, work_dir)
    source_dir = _extract_sdist(sdist_path, work_dir)
    if not any(
        (source_dir / marker).exists()
        for marker in ("pyproject.toml", "setup.py")
    ):
        raise RuntimeError(
            f"Extracted sdist {sdist_path.name} has no pyproject.toml or "
            f"setup.py in {source_dir}"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy() | env_overrides
    _run_command(
        [
            *_pip_command(),
            "wheel",
            "--no-deps",
            "--wheel-dir",
            str(out_dir),
            str(source_dir),
        ],
        env=env,
    )

    prefix = f"{re.sub(r'[-_.]+', '_', name).lower()}-{version}-"
    matches = sorted(
        wheel
        for wheel in out_dir.glob("*.whl")
        if wheel.name.lower().startswith(prefix)
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one wheel matching {prefix!r} in {out_dir}, "
            f"found {[wheel.name for wheel in matches]}"
        )
    wheel = matches[0]
    check = verify_wheel(wheel, expected_target="shims")
    if not check.ok:
        wheel.unlink(missing_ok=True)
        raise RuntimeError(
            f"{name}=={version} built wheel {wheel.name} failed pure-Python "
            f"verification: {'; '.join(check.errors)}"
        )
    logger.info("Built pure sdist wheel {}", wheel)
    return wheel


def build_all_shims(
    manifest_path: Path,
    out_dir: Path,
    results_dir: Path | None = None,
    include_sdists: bool = True,
) -> list[Path]:
    """Build every wheel declared in *manifest_path* and verify each as shims."""
    with manifest_path.open("rb") as handle:
        data = tomllib.load(handle)

    local_shims = data.get("local_shims", {})
    pure_sdists = data.get("pure_sdists", {})
    manifest_root = manifest_path.parent

    built: list[Path] = []
    for name in sorted(local_shims):
        entry = local_shims[name]
        pkg_dir = manifest_root / str(entry["path"])
        built.append(build_local_shim(pkg_dir, out_dir))

    if include_sdists:
        with tempfile.TemporaryDirectory(prefix="build-shims-") as tmp:
            work_dir = Path(tmp)
            for name in sorted(pure_sdists):
                entry = pure_sdists[name]
                env_overrides = {
                    str(key): str(value)
                    for key, value in dict(entry.get("env", {})).items()
                }
                built.append(
                    build_pure_sdist_wheel(
                        name,
                        str(entry["version"]),
                        out_dir,
                        env_overrides,
                        work_dir,
                    )
                )

    failures: list[str] = []
    for wheel in sorted(built):
        result = verify_wheel(wheel, expected_target="shims")
        if results_dir is not None:
            results_dir.mkdir(parents=True, exist_ok=True)
            result_path = results_dir / f"{wheel.stem}.json"
            result_path.write_text(
                json.dumps(asdict(result), indent=2) + "\n",
                encoding="utf-8",
            )
        if result.ok:
            logger.info("Verified {} ({})", result.wheel, result.target)
        else:
            logger.error(
                "Verification failed for {}: {}",
                result.wheel,
                result.errors,
            )
            failures.append(f"{result.wheel}: {'; '.join(result.errors)}")

    if failures:
        raise RuntimeError(
            "Wheel verification failed for shims: " + " | ".join(failures)
        )
    return built


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify pure-Python shim wheels declared in shims.toml."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("shims.toml"),
        help="Path to shims.toml (default: shims.toml)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("shims-wheels"),
        help="Directory to write built wheels into (default: shims-wheels)",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("shims-results"),
        help="Directory to write per-wheel result JSONs into (default: shims-results)",
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Only build local shim packages; skip pure PyPI sdists",
    )
    parser.add_argument(
        "--log-jsonl",
        type=Path,
        default=None,
        help="Optional JSONL log file path",
    )
    args = parser.parse_args(argv)

    configure_logging(jsonl_path=args.log_jsonl)
    try:
        built = build_all_shims(
            args.manifest,
            args.out_dir,
            results_dir=args.results_dir,
            include_sdists=not args.local_only,
        )
    except (RuntimeError, ValueError, OSError) as exc:
        logger.error("{}", exc)
        return 1
    logger.info("Built and verified {} wheels", len(built))
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
