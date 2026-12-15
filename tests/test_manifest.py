from pathlib import Path

import pytest

from scripts.manifest import PackageSpec, build_matrix, load_manifest


def test_load_manifest_reads_repo_packages():
    specs = load_manifest(Path("packages.toml"))
    names = [s.name for s in specs]
    assert names == ["jellyfish", "lap"]
    assert specs[0].rust is True
    assert specs[1].build_requires == ("numpy",)


def test_load_manifest_rejects_unknown_target(tmp_path: Path):
    bad = tmp_path / "packages.toml"
    bad.write_text('[packages.foo]\nversion = "1.0"\ntargets = ["ios"]\nimport_test = "import foo"\n')
    with pytest.raises(ValueError, match="Unknown target"):
        load_manifest(bad)


def test_build_matrix_filters_by_target():
    specs = [
        PackageSpec("jellyfish", "1.3.0", ("android-app", "termux"), True, (), "import jellyfish"),
        PackageSpec("onlyapp", "1.0.0", ("android-app",), False, (), "import onlyapp"),
    ]
    rows = build_matrix(specs, "termux")
    assert len(rows) == 1
    assert rows[0]["name"] == "jellyfish"
    assert rows[0]["version"] == "1.3.0"
    assert rows[0]["rust"] is True
