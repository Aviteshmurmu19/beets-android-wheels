"""Write the GitHub Step Summary and compact agent handoff report."""

import argparse
import json
import os
from pathlib import Path

MAX_LINES = 120


def _cell(value: object, limit: int = 120) -> str:
    text = " ".join(str(value).split())
    text = text.replace("|", "\\|")
    if len(text) > limit:
        text = text[: limit - 3] + "..."
    return text


def _errors(result: dict[str, object]) -> list[str]:
    raw = result.get("errors", [])
    if isinstance(raw, list):
        return [str(item) for item in raw]
    if raw:
        return [str(raw)]
    return []


def _passed(result: dict[str, object]) -> bool:
    # 16 KB alignment is mandatory, so page_size_ok=False fails overall
    # even when ok=True. A missing page_size_ok key defaults to pass for
    # backward compat with older result files.
    return (
        bool(result.get("ok"))
        and bool(result.get("page_size_ok", True))
        and not _errors(result)
    )


def _load_results(results_dir: Path) -> list[dict[str, object]]:
    if not results_dir.exists():
        return []
    results: list[dict[str, object]] = []
    for path in sorted(results_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            results.append(data)
    return results


def render_summary(
    results: list[dict[str, object]], stage: str, run_id: str | None = None
) -> str:
    """Render *results* as a compact Markdown handoff report (<=120 lines)."""
    ordered = sorted(results, key=lambda r: str(r.get("wheel", "")))
    passed = sum(1 for result in ordered if _passed(result))
    failed = len(ordered) - passed

    header: list[str] = [
        "# Latest Status — beets-android-wheels (Repo 1)",
        "",
        "## 1. Stage & Current Goal",
        _cell(stage),
        "",
        "## 2. State",
        f"- Wheels checked: {len(ordered)}",
        f"- Passed: {passed}",
        f"- Failed: {failed}",
    ]
    if run_id is not None:
        header.append(f"- Run ID: {_cell(run_id)}")
    header += [
        "",
        "## 3. Checks Run",
        "",
        "| Wheel | Target | Status | 16 KB | Errors |",
        "|---|---|---|---|---|",
    ]

    rows: list[str] = []
    for result in ordered:
        errors = _errors(result)
        status = "PASS" if _passed(result) else "FAIL"
        page = result.get("page_size_ok")
        page_cell = "PASS" if page is True else "FAIL" if page is False else "-"
        errors_cell = "0" if not errors else f"{len(errors)}: {_cell(errors[0], 80)}"
        rows.append(
            f"| {_cell(result.get('wheel', ''), 100)} "
            f"| {_cell(result.get('target', ''), 40)} "
            f"| {status} | {page_cell} | {errors_cell} |"
        )

    failure_lines: list[str] = []
    for result in ordered:
        if _passed(result):
            continue
        wheel = _cell(result.get("wheel", ""), 100)
        errors = _errors(result) or [
            f"ok={result.get('ok')!r}, page_size_ok={result.get('page_size_ok')!r}"
        ]
        failure_lines.append(f"- `{wheel}`: {_cell(errors[0], 160)}")
        failure_lines.extend(f"  - {_cell(error, 160)}" for error in errors[1:])
    if not failure_lines:
        if not ordered:
            failure_lines = [
                (
                    "No wheels were checked — the build produced no results. "
                    "Check the CI logs."
                )
            ]
        else:
            failure_lines = ["None."]

    # Reserve lines for: blank, section 4 heading, >=1 failure line,
    # blank, section 5 heading, next-step line, plus truncation slack.
    reserve = 8
    max_rows = max(0, MAX_LINES - len(header) - reserve)
    if len(rows) > max_rows:
        rows = rows[: max(0, max_rows - 1)]
        rows.append("| ... truncated ... | | | | |")

    # Lines after the rows: blank + heading + failures + blank + heading + next.
    max_failures = max(1, MAX_LINES - (len(header) + len(rows)) - 5)
    if len(failure_lines) > max_failures:
        failure_lines = failure_lines[: max(0, max_failures - 1)]
        failure_lines.append("- ... truncated ...")

    if failed or not ordered:
        next_step = "Investigate the failures above and the CI logs — do not publish."
    else:
        next_step = "Publish the verified wheels / proceed to the next plan task."
    lines = [
        *header,
        *rows,
        "",
        "## 4. Verbatim Failure Excerpt",
        *failure_lines,
        "",
        "## 5. Next Single Step / Blocker",
        next_step,
    ]
    if len(lines) > MAX_LINES:  # defensive hard cap
        lines = [*lines[: MAX_LINES - 1], "... truncated ..."]
    return "\n".join(lines) + "\n"


def write_summary(
    results_dir: Path,
    report_path: Path,
    stage: str,
    step_summary_path: Path | None = None,
) -> None:
    """Read result JSONs in *results_dir* and write report + Step Summary."""
    text = render_summary(_load_results(results_dir), stage)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text, encoding="utf-8")

    target = step_summary_path
    if target is None and os.environ.get("GITHUB_STEP_SUMMARY"):
        target = Path(os.environ["GITHUB_STEP_SUMMARY"])
    if target is not None and target != report_path:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write(text)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Write the Step Summary and agent handoff report."
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results"),
        help="Directory of WheelCheckResult JSON files (default: results)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("reports/latest-status.md"),
        help="Handoff report path (default: reports/latest-status.md)",
    )
    parser.add_argument(
        "--stage",
        default="Stage 1",
        help="Stage label for the report (default: Stage 1)",
    )
    parser.add_argument(
        "--step-summary",
        type=Path,
        default=None,
        help="Step Summary path (default: $GITHUB_STEP_SUMMARY when set)",
    )
    parser.add_argument(
        "--fail-on-empty",
        action="store_true",
        help="Exit 1 when zero result JSONs were loaded",
    )
    args = parser.parse_args()
    write_summary(
        args.results_dir, args.report, args.stage, step_summary_path=args.step_summary
    )
    results = _load_results(args.results_dir)
    failed = any(not _passed(r) for r in results)
    if args.fail_on_empty and not results:
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
