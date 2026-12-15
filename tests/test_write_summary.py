import json
import os
import sys
from pathlib import Path

from scripts.write_summary import main, render_summary, write_summary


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


def _section(txt: str, heading: str) -> str:
    return txt.split(heading, 1)[1]


def test_render_summary_failures_listed_and_next_step_says_do_not_publish():
    txt = render_summary(
        [
            {
                "wheel": "goodpkg-1.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "ok": True,
                "page_size_ok": True,
                "errors": [],
            },
            {
                "wheel": "badpkg-1.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "ok": True,
                "page_size_ok": False,
                "errors": ["p_align 0x1000 < 0x4000 on lib/bad.so"],
            },
            {
                "wheel": "otherbad-2.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "ok": False,
                "page_size_ok": True,
                "errors": ["missing native module"],
            },
        ],
        stage="Stage 1",
    )
    assert len(txt.splitlines()) <= 120
    section4 = _section(txt, "## 4. Verbatim Failure Excerpt").split("## 5.", 1)[0]
    assert "badpkg-1.0" in section4
    assert "p_align 0x1000" in section4
    assert "otherbad-2.0" in section4
    assert "missing native module" in section4
    assert "goodpkg-1.0" not in section4
    section5 = _section(txt, "## 5. Next Single Step / Blocker")
    assert "Investigate" in section5
    assert "CI logs" in section5
    assert "do not publish" in section5.lower()
    assert "Publish the verified wheels" not in section5


def test_render_summary_zero_results_says_no_wheels_checked_and_do_not_publish():
    txt = render_summary([], stage="Stage 1")
    assert len(txt.splitlines()) <= 120
    section4 = _section(txt, "## 4. Verbatim Failure Excerpt").split("## 5.", 1)[0]
    assert "None." not in section4
    assert "no wheels were checked" in section4.lower()
    assert "CI logs" in section4
    section5 = _section(txt, "## 5. Next Single Step / Blocker")
    assert "Investigate" in section5
    assert "CI logs" in section5
    assert "do not publish" in section5.lower()
    assert "Publish the verified wheels" not in section5


def test_render_summary_all_pass_keeps_publish_next_step():
    txt = render_summary(
        [
            {
                "wheel": "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
                "target": "android-app",
                "ok": True,
                "page_size_ok": True,
                "errors": [],
            }
        ],
        stage="Stage 1",
    )
    section5 = _section(txt, "## 5. Next Single Step / Blocker")
    assert "Publish the verified wheels" in section5
    assert "proceed to the next plan task" in section5
    assert "do not publish" not in section5.lower()


def test_main_exit_codes_all_pass_zero_any_fail_one(tmp_path: Path, monkeypatch):
    def run_main(results: list[dict[str, object]]) -> int:
        rdir = tmp_path / "results"
        rdir.mkdir(exist_ok=True)
        for old in rdir.glob("*.json"):
            old.unlink()
        for i, result in enumerate(results):
            (rdir / f"result{i}.json").write_text(json.dumps(result), encoding="utf-8")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "write_summary.py",
                "--results-dir",
                str(rdir),
                "--report",
                str(tmp_path / "latest-status.md"),
                "--stage",
                "Stage 1",
            ],
        )
        return main()

    passed = {
        "wheel": "goodpkg-1.0.whl",
        "ok": True,
        "page_size_ok": True,
        "errors": [],
    }
    assert run_main([passed]) == 0
    # page_size_ok=False must fail (exit 1) even when ok=True.
    assert run_main([{**passed, "page_size_ok": False, "errors": []}]) == 1
    assert run_main([{**passed, "ok": False, "errors": ["boom"]}]) == 1


def test_main_fail_on_empty_empty_dir_exit_1_report_written(tmp_path: Path, monkeypatch):
    rdir = tmp_path / "results"
    rdir.mkdir()
    report = tmp_path / "latest-status.md"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "write_summary.py",
            "--results-dir",
            str(rdir),
            "--report",
            str(report),
            "--stage",
            "Stage 1",
            "--fail-on-empty",
        ],
    )
    assert main() == 1
    assert report.exists()
    assert "No wheels were checked" in report.read_text(encoding="utf-8")


def test_main_without_fail_on_empty_empty_dir_exit_0(tmp_path: Path, monkeypatch):
    rdir = tmp_path / "results"
    rdir.mkdir()
    report = tmp_path / "latest-status.md"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "write_summary.py",
            "--results-dir",
            str(rdir),
            "--report",
            str(report),
            "--stage",
            "Stage 1",
        ],
    )
    assert main() == 0
    assert report.exists()
