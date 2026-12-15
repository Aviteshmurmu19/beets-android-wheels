"""Parse ``packages.toml`` and generate GitHub Actions matrix JSON."""

import argparse
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

VALID_TARGETS: frozenset[str] = frozenset({"android-app", "termux"})


@dataclass(frozen=True)
class PackageSpec:
    name: str
    version: str
    targets: tuple[str, ...]
    rust: bool
    build_requires: tuple[str, ...]
    import_test: str


def load_manifest(path: Path) -> list[PackageSpec]:
    """Load and validate ``packages.toml`` at *path*."""
    with path.open("rb") as handle:
        data = tomllib.load(handle)

    packages = data.get("packages", {})
    specs: list[PackageSpec] = []
    for name, entry in packages.items():
        version = str(entry.get("version", "")).strip()
        if not version:
            raise ValueError(f"Package {name!r} must declare a non-empty version")
        import_test = str(entry.get("import_test", "")).strip()
        if not import_test:
            raise ValueError(f"Package {name!r} must declare a non-empty import_test")
        targets = tuple(str(target) for target in entry.get("targets", ()))
        for target in targets:
            if target not in VALID_TARGETS:
                raise ValueError(
                    f"Unknown target {target!r} for package {name!r}; "
                    f"valid targets are {sorted(VALID_TARGETS)}"
                )
        specs.append(
            PackageSpec(
                name=name,
                version=version,
                targets=targets,
                rust=bool(entry.get("rust", False)),
                build_requires=tuple(
                    str(requirement) for requirement in entry.get("build_requires", ())
                ),
                import_test=import_test,
            )
        )
    return specs


def build_matrix(specs: list[PackageSpec], target: str) -> list[dict[str, object]]:
    """Return matrix include rows for packages that target *target*."""
    if target not in VALID_TARGETS:
        raise ValueError(
            f"Unknown target {target!r}; valid targets are {sorted(VALID_TARGETS)}"
        )
    return [
        {
            "name": spec.name,
            "version": spec.version,
            "targets": list(spec.targets),
            "rust": spec.rust,
            "build_requires": list(spec.build_requires),
            "import_test": spec.import_test,
        }
        for spec in specs
        if target in spec.targets
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a GitHub Actions matrix.")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("packages.toml"),
        help="Path to packages.toml (default: packages.toml)",
    )
    parser.add_argument(
        "--target",
        choices=sorted(VALID_TARGETS),
        default="android-app",
        help="Target to build the matrix for (default: android-app)",
    )
    args = parser.parse_args()
    specs = load_manifest(args.manifest)
    print(json.dumps({"include": build_matrix(specs, args.target)}))


if __name__ == "__main__":
    main()
