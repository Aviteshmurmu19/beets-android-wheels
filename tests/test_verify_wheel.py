import struct
import zipfile
from pathlib import Path

import pytest

from scripts.verify_wheel import verify_wheel


def _make_minimal_elf64(p_align: int, needed: tuple[str, ...] = ()) -> bytes:
    # Minimal 64-bit little-endian ELF: one PT_LOAD phdr (64B ehdr + 56B phdr).
    # With *needed*, also emit a PT_DYNAMIC segment (DT_NEEDED + DT_STRTAB +
    # DT_STRSZ + DT_NULL) and a string table. PT_LOAD maps file offset ==
    # vaddr (base 0), so DT_STRTAB's vaddr is its file offset.
    phnum = 2 if needed else 1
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
        phnum,
        0,
        0,
        0,
    )
    phdr = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 120, 120, p_align)
    if not needed:
        return ehdr + phdr
    strtab = b"\x00"
    offsets: list[int] = []
    for lib in needed:
        offsets.append(len(strtab))
        strtab += lib.encode() + b"\x00"
    strtab_offset = 64 + 56 * phnum
    dyn_offset = strtab_offset + len(strtab)
    dyn_entries = [(1, off) for off in offsets]
    dyn_entries += [(5, strtab_offset), (10, len(strtab)), (0, 0)]
    dyn_bytes = b"".join(struct.pack("<qQ", tag, val) for tag, val in dyn_entries)
    total = dyn_offset + len(dyn_bytes)
    load_phdr = struct.pack(
        "<IIQQQQQQ", 1, 5, 0, 0, 0, total, total, p_align
    )
    dyn_phdr = struct.pack(
        "<IIQQQQQQ",
        2,  # PT_DYNAMIC
        4,  # PF_R
        dyn_offset,
        dyn_offset,
        dyn_offset,
        len(dyn_bytes),
        len(dyn_bytes),
        8,
    )
    return ehdr + load_phdr + dyn_phdr + strtab + dyn_bytes


def _make_minimal_elf32(needed: tuple[str, ...] = ()) -> bytes:
    # Minimal 32-bit little-endian ELF (52B ehdr + 32B phdrs), ARM machine.
    # Same PT_LOAD (offset == vaddr) + optional PT_DYNAMIC layout as 64-bit.
    phnum = 2 if needed else 1
    ehdr = struct.pack(
        "<16sHHIIIIIHHHHHH",
        b"\x7fELF\x01\x01\x01" + b"\x00" * 9,
        3,
        40,  # EM_ARM
        1,
        0,
        52,
        0,
        0,
        52,
        32,
        phnum,
        0,
        0,
        0,
    )
    if not needed:
        phdr = struct.pack("<IIIIIIII", 1, 0, 0, 0, 84, 84, 5, 0x1000)
        return ehdr + phdr
    strtab = b"\x00"
    offsets: list[int] = []
    for lib in needed:
        offsets.append(len(strtab))
        strtab += lib.encode() + b"\x00"
    strtab_offset = 52 + 32 * phnum
    dyn_offset = strtab_offset + len(strtab)
    dyn_entries = [(1, off) for off in offsets]
    dyn_entries += [(5, strtab_offset), (10, len(strtab)), (0, 0)]
    dyn_bytes = b"".join(struct.pack("<iI", tag, val) for tag, val in dyn_entries)
    total = dyn_offset + len(dyn_bytes)
    load_phdr = struct.pack(
        "<IIIIIIII", 1, 0, 0, 0, total, total, 5, 0x1000
    )
    dyn_phdr = struct.pack(
        "<IIIIIIII",
        2,
        dyn_offset,
        dyn_offset,
        dyn_offset,
        len(dyn_bytes),
        len(dyn_bytes),
        4,
        4,
    )
    return ehdr + load_phdr + dyn_phdr + strtab + dyn_bytes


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


def test_verify_wheel_fails_libstdcxx_dt_needed_but_page_size_ok(tmp_path: Path):
    whl = _make_wheel(
        tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        _make_minimal_elf64(0x4000, needed=("libstdc++.so.6",)),
    )
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is False
    assert res.page_size_ok is True
    assert any(
        "_rustyfish" in e and "libstdc++.so.6" in e for e in res.errors
    )


def test_verify_wheel_passes_allowed_android_dt_needed(tmp_path: Path):
    whl = _make_wheel(
        tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        _make_minimal_elf64(0x4000, needed=("libc.so", "libc++_shared.so")),
    )
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is True
    assert res.page_size_ok is True
    assert res.errors == ()


def test_verify_wheel_fails_forbidden_dt_needed_32bit(tmp_path: Path):
    # DT_NEEDED check must run even when 16 KB alignment does not apply (32-bit).
    whl_path = tmp_path / "lap-0.5.14-cp314-cp314-android_24_armeabi_v7a.whl"
    with zipfile.ZipFile(whl_path, "w") as zf:
        zf.writestr(
            "lap/_lap.cpython-314-arm-linux-androideabi.so",
            _make_minimal_elf32(needed=("libc.so.6",)),
        )
    res = verify_wheel(whl_path, expected_target="termux")
    assert res.ok is False
    assert res.page_size_ok is True
    assert any("_lap" in e and "libc.so.6" in e for e in res.errors)


def test_verify_wheel_shims_passes_pure_py3_none_any(tmp_path: Path):
    whl = tmp_path / "lap-0.99.0-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("lap/__init__.py", "def lapjv(c): pass\n")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is True
    assert res.page_size_ok is True
    assert res.errors == ()


def test_verify_wheel_shims_rejects_any_so_member(tmp_path: Path):
    whl = tmp_path / "pyyaml-6.0.5-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("yaml/__init__.py", "")
        zf.writestr("yaml/_yaml.cpython-313-x86_64-linux-gnu.so", b"\x7fELF")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is False
    assert any("_yaml" in e and ".so" in e for e in res.errors)


def test_verify_wheel_shims_rejects_platform_specific_tag(tmp_path: Path):
    whl = tmp_path / "pyyaml-6.0.5-cp313-cp313-linux_x86_64.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("yaml/__init__.py", "")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is False
    assert any("py3-none-any" in e for e in res.errors)


@pytest.mark.parametrize(
    "filename",
    [
        "demo-1.0-cp313-none-any.whl",
        "demo-1.0-py2-none-any.whl",
    ],
)
def test_verify_wheel_shims_rejects_non_py3_interpreter_tag(
    tmp_path: Path, filename: str
):
    whl = tmp_path / filename
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("demo/__init__.py", "")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is False
    assert any("py3-none-any" in e for e in res.errors)
