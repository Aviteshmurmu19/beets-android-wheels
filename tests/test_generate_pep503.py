import hashlib
from pathlib import Path

from scripts.generate_pep503 import generate_index, normalize_name


def test_normalize_name_follows_pep503():
    assert normalize_name("PyYAML") == "pyyaml"
    assert normalize_name("charset_normalizer") == "charset-normalizer"
    assert normalize_name("Foo.Bar__Baz") == "foo-bar-baz"


def test_generate_index_creates_normalized_dirs_with_sha256(tmp_path: Path):
    wdir = tmp_path / "wheels"
    odir = tmp_path / "simple"
    wdir.mkdir()
    whl = wdir / "charset_normalizer-3.5.3-cp314-cp314-android_24_arm64_v8a.whl"
    whl.write_bytes(b"wheel-content")
    sha = hashlib.sha256(b"wheel-content").hexdigest()

    root = generate_index(
        wdir, odir, base_url="https://github.com/u/r/releases/download/v1"
    )
    assert 'href="charset-normalizer/"' in root.read_text(encoding="utf-8")
    pkg_html = (odir / "charset-normalizer" / "index.html").read_text(
        encoding="utf-8"
    )
    assert (
        f"https://github.com/u/r/releases/download/v1/{whl.name}#sha256={sha}"
        in pkg_html
    )


def test_generate_index_handles_empty_wheel_dir(tmp_path: Path):
    wdir = tmp_path / "empty"
    odir = tmp_path / "simple"
    wdir.mkdir()
    root = generate_index(wdir, odir)
    assert root.exists()
    assert "<!DOCTYPE html>" in root.read_text(encoding="utf-8")
