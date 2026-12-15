import json
import os
from pathlib import Path

from scripts.write_summary import render_summary, write_summary


def test_write_summary_outputs_table_and_stays_under_120_lines(tmp_path: Path):
    rdir = tmp_path / "results"
    rdir.mkdir()
    (rdir / "jellyfish.json").write_text(json.dumps({
        "wheel": "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        "target": "android-app",
        "abis": ["android_24_arm64_v8a"],
        "ok": True,
        "page_size_ok": True,
        "errors": [],
    }))
    report = tmp_path / "latest-status.md"
    gh_sum = tmp_path / "gh_summary.md"

    write_summary(rdir, report, stage="Stage 1", step_summary_path=gh_sum)
    txt = report.read_text(encoding="utf-8")
    assert "jellyfish-1.3.0" in txt
    assert "PASS" in txt
    assert len(txt.splitlines()) <= 120
    assert gh_sum.read_text(encoding="utf-8") == txt


def test_render_summary_failure_stays_under_120_lines(tmp_path: Path):
    results = [
        {
            "wheel": f"pkg{i}-1.0-cp314-cp314-android_24_arm64_v8a.whl",
            "target": "android-app",
            "abis": ["android_24_arm64_v8a"],
            "ok": False,
            "page_size_ok": False,
            "errors": ["p_align 0x1000 < 0x4000 on lib/x.so " + "x" * 300] * 5,
        }
        for i in range(150)
    ]
    txt = render_summary(results, stage="Stage 1", run_id="4242")
    assert len(txt.splitlines()) <= 120
    assert "FAIL" in txt
    assert "4242" in txt
    assert "truncated" in txt.lower()


def test_write_summary_defaults_to_github_step_summary_env(tmp_path: Path, monkeypatch):
    rdir = tmp_path / "results"
    rdir.mkdir()
    report = tmp_path / "latest-status.md"
    gh_sum = tmp_path / "env_summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(gh_sum))
    write_summary(rdir, report, stage="Stage 2")
    assert gh_sum.read_text(encoding="utf-8") == report.read_text(encoding="utf-8")
    assert "Stage 2" in report.read_text(encoding="utf-8")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert os.environ.get("GITHUB_STEP_SUMMARY") is None


def test_render_summary_page_size_failure_is_overall_fail():
    # 16 KB alignment is mandatory: ok=True must not mask page_size_ok=False.
    txt = render_summary(
        [
            {
                "wheel": "badpage-1.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "abis": ["android_24_arm64_v8a"],
                "ok": True,
                "page_size_ok": False,
                "errors": [],
            }
        ],
        stage="Stage 1",
    )
    assert "| FAIL | FAIL |" in txt
    assert "- Passed: 0" in txt
    assert "- Failed: 1" in txt
    assert "badpage-1.0" in txt.split("## 4. Verbatim Failure Excerpt", 1)[1]


def test_render_summary_missing_page_size_ok_is_pass_backward_compat():
    # Backward compat choice: a missing page_size_ok key counts as pass
    # (older result files predate the field); only explicit False fails.
    txt = render_summary(
        [
            {
                "wheel": "legacy-1.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "abis": ["android_24_arm64_v8a"],
                "ok": True,
                "errors": [],
            }
        ],
        stage="Stage 1",
    )
    assert "| PASS | - |" in txt
    assert "- Passed: 1" in txt
    assert "- Failed: 0" in txt


def test_write_summary_empty_results_dir(tmp_path: Path):
    rdir = tmp_path / "results"
    rdir.mkdir()
    report = tmp_path / "nested" / "latest-status.md"
    write_summary(rdir, report, stage="Stage 1")
    txt = report.read_text(encoding="utf-8")
    assert len(txt.splitlines()) <= 120
    assert "Wheel" in txt and "Status" in txt
