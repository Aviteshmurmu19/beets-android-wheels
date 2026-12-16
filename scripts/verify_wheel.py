"""Verify PEP 425 wheel tags, 16 KB ELF page alignment, and DT_NEEDED libs."""

import argparse
import io
import json
import struct
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

from elftools.common.exceptions import ELFError
from elftools.elf.elffile import ELFFile
from loguru import logger
from packaging.utils import InvalidWheelFilename, parse_wheel_filename

from scripts.logging_setup import configure_logging

PAGE_SIZE_16KB = 0x4000

_ANDROID_APP_ABIS = ("arm64_v8a", "x86_64")
_64BIT_ABIS = frozenset({"arm64_v8a", "aarch64", "x86_64"})
_KNOWN_ABI_SUFFIXES = (
    "armeabi_v7a",
    "armeabi-v7a",
    "arm64_v8a",
    "arm64-v8a",
    "aarch64",
    "armv7l",
    "x86_64",
    "armv7",
    "v8a",
    "v7a",
    "arm",
    "x86",
)


@dataclass(frozen=True)
class WheelCheckResult:
    wheel: str
    target: str
    abis: tuple[str, ...]
    ok: bool
    page_size_ok: bool
    errors: tuple[str, ...]


def _abi_from_platform(platform: str) -> str:
    for suffix in _KNOWN_ABI_SUFFIXES:
        if platform == suffix or platform.endswith(f"_{suffix}"):
            return suffix.replace("-", "_")
    return platform


def _is_android_app_platform(platform: str) -> bool:
    return platform.startswith("android_24_") and platform.endswith(_ANDROID_APP_ABIS)


def _is_forbidden_dt_needed(lib: str) -> bool:
    return lib == "libc.so.6" or lib.startswith(("ld-linux", "libstdc++.so"))


def _dt_needed_libs(segment: object) -> list[str]:
    iter_tags = getattr(segment, "iter_tags", None)
    if iter_tags is None:
        return []
    libs: list[str] = []
    for tag in iter_tags():
        lib = getattr(tag, "needed", None)
        if isinstance(lib, str) and lib:
            libs.append(lib)
    return libs


def verify_wheel(wheel_path: Path, expected_target: str) -> WheelCheckResult:
    """Check *wheel_path* tags, 16 KB-align its .so files, and reject glibc DT_NEEDED.

    For ``expected_target == "shims"`` instead require ``py3-none-any`` and
    zero native members (``.so``/``.pyd``/``.dylib``); ``page_size_ok`` stays
    ``True`` because there are no ELF binaries to check.
    """
    errors: list[str] = []
    page_size_ok = True

    abis: tuple[str, ...] = ()
    try:
        _name, _version, _build, tags = parse_wheel_filename(wheel_path.name)
    except InvalidWheelFilename as exc:
        errors.append(f"{wheel_path.name}: invalid wheel filename: {exc}")
        tags = frozenset()  # type: ignore[assignment]

    platforms = sorted({tag.platform for tag in tags})
    abis = tuple(sorted({_abi_from_platform(platform) for platform in platforms}))

    if expected_target == "android-app":
        for platform in platforms:
            if not _is_android_app_platform(platform):
                errors.append(
                    f"{wheel_path.name}: platform tag {platform!r} is not an "
                    "android_24 arm64_v8a/x86_64 tag"
                )
    elif expected_target == "shims":
        if not tags or not all(
            tag.interpreter == "py3"
            and tag.abi == "none"
            and tag.platform == "any"
            for tag in tags
        ):
            errors.append(
                f"{wheel_path.name}: tag is not py3-none-any "
                "(interpreter='py3', abi='none' and platform='any' "
                "required for shims)"
            )
    elif expected_target != "termux":
        errors.append(f"{wheel_path.name}: unknown target {expected_target!r}")

    requires_16kb = any(abi in _64BIT_ABIS for abi in abis)

    try:
        wheel_zip = zipfile.ZipFile(wheel_path)
    except (OSError, zipfile.BadZipFile) as exc:
        errors.append(f"{wheel_path.name}: cannot open wheel zip: {exc}")
        return WheelCheckResult(
            wheel=wheel_path.name,
            target=expected_target,
            abis=abis,
            ok=False,
            page_size_ok=False,
            errors=tuple(errors),
        )

    with wheel_zip:
        for member in sorted(wheel_zip.namelist()):
            if expected_target == "shims":
                if member.endswith((".so", ".pyd", ".dylib")):
                    errors.append(
                        f"{member}: native binary member is not allowed in a "
                        "shims wheel (py3-none-any, zero .so/.pyd/.dylib)"
                    )
                continue
            if not member.endswith(".so"):
                continue
            data = wheel_zip.read(member)
            try:
                elf = ELFFile(io.BytesIO(data))
                segments = list(elf.iter_segments())
            except (ELFError, EOFError, IndexError, ValueError, struct.error) as exc:
                errors.append(f"{member}: invalid ELF: {exc}")
                if requires_16kb:
                    page_size_ok = False
                continue
            for segment in segments:
                if segment.header.p_type != "PT_DYNAMIC":
                    continue
                try:
                    needed_libs = _dt_needed_libs(segment)
                except (ELFError, EOFError, IndexError, ValueError, struct.error) as exc:
                    errors.append(f"{member}: invalid ELF: {exc}")
                    continue
                for lib in needed_libs:
                    if _is_forbidden_dt_needed(lib):
                        errors.append(
                            f"{member}: DT_NEEDED {lib} is a forbidden "
                            f"desktop/glibc library for {expected_target}"
                        )
            if not requires_16kb:
                continue
            for segment in segments:
                if segment.header.p_type != "PT_LOAD":
                    continue
                p_align = int(segment.header.p_align)
                if p_align < PAGE_SIZE_16KB:
                    page_size_ok = False
                    errors.append(
                        f"{member}: PT_LOAD p_align {hex(p_align)} "
                        f"is below 0x4000 (16 KB page size) for {expected_target}"
                    )

    return WheelCheckResult(
        wheel=wheel_path.name,
        target=expected_target,
        abis=abis,
        ok=not errors,
        page_size_ok=page_size_ok,
        errors=tuple(errors),
    )


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify PEP 425 wheel tags and 16 KB ELF alignment."
    )
    parser.add_argument("--wheel", type=Path, required=True, help="Wheel to verify")
    parser.add_argument(
        "--target",
        choices=["android-app", "termux", "shims"],
        default="android-app",
        help="Expected target (default: android-app)",
    )
    parser.add_argument(
        "--result-json",
        type=Path,
        default=None,
        help="Write WheelCheckResult as JSON to this path",
    )
    args = parser.parse_args(argv)

    configure_logging()
    result = verify_wheel(args.wheel, expected_target=args.target)

    if args.result_json is not None:
        args.result_json.parent.mkdir(parents=True, exist_ok=True)
        args.result_json.write_text(
            json.dumps(asdict(result), indent=2) + "\n", encoding="utf-8"
        )

    if result.ok:
        logger.info("PASS {} ({})", result.wheel, result.target)
    else:
        for error in result.errors:
            logger.error("FAIL {}", error)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(cli())
