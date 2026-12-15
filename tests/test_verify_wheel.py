import struct
import zipfile
from pathlib import Path

from scripts.verify_wheel import verify_wheel


def _make_minimal_elf64(p_align: int) -> bytes:
    # Minimal 64-bit little-endian ELF with one PT_LOAD program header (64B ehdr + 56B phdr)
    ehdr = struct.pack(
        "<16sHHIQQQIHHHHHH",
        b"\x7fELF\x02\x01\x01" + b"\x00" * 9,
        3,
        183,
        1,
        0,
        64,
        0,
        0,
        64,
        56,
        1,
        0,
        0,
        0,
    )
    phdr = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 120, 120, p_align)
    return ehdr + phdr


def _make_wheel(path: Path, so_bytes: bytes) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "jellyfish/_rustyfish.cpython-314-aarch64-linux-android.so", so_bytes
        )
    return path


def test_verify_wheel_passes_16kb_aligned_android_wheel(tmp_path: Path):
    whl = _make_wheel(
        tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        _make_minimal_elf64(0x4000),
    )
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is True
    assert res.page_size_ok is True
    assert res.errors == ()


def test_verify_wheel_fails_4kb_aligned_so_with_exact_member_and_hex(tmp_path: Path):
    whl = _make_wheel(
        tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        _make_minimal_elf64(0x1000),
    )
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is False
    assert res.page_size_ok is False
    assert any("_rustyfish" in e and "0x1000" in e for e in res.errors)
