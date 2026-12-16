from pathlib import Path

from scripts.build_shims import build_all_shims
from scripts.generate_pep503 import generate_index
from scripts.verify_wheel import verify_wheel


def test_build_local_shims_produces_verified_zero_so_wheels_and_pep503(tmp_path: Path):
    out_dir = tmp_path / "wheels"
    res_dir = tmp_path / "results"
    built = build_all_shims(Path("shims.toml"), out_dir, results_dir=res_dir, include_sdists=False)
    names = sorted(p.name for p in built)
    assert names == [
        "jellyfish-1.99.0-py3-none-any.whl",
        "lap-0.99.0-py3-none-any.whl",
        "numpy-2.99.0-py3-none-any.whl",
    ]
    for whl in built:
        check = verify_wheel(whl, expected_target="shims")
        assert check.ok is True, check.errors
    assert len(list(res_dir.glob("*.json"))) == 3

    idx_root = generate_index(out_dir, tmp_path / "simple")
    html = idx_root.read_text(encoding="utf-8")
    assert 'href="jellyfish/"' in html
    assert 'href="lap/"' in html
    assert 'href="numpy/"' in html
