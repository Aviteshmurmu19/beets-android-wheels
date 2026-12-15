import json
from pathlib import Path

from loguru import logger

from scripts.logging_setup import configure_logging


def test_configure_logging_writes_valid_jsonl_and_hides_local_secrets(
    tmp_path: Path, capsys
):
    jsonl = tmp_path / "run.jsonl"
    configure_logging(jsonl_path=jsonl, level="INFO")
    sentinel = "ghp_SUPER_SECRET_SENTINEL_99999"

    def explode():
        gh_token = sentinel  # noqa: F841
        raise RuntimeError("boom")

    try:
        explode()
    except RuntimeError:
        logger.exception("operation failed")

    err_output = capsys.readouterr().err
    raw_jsonl = jsonl.read_text(encoding="utf-8")
    assert sentinel not in err_output
    assert sentinel not in raw_jsonl
    records = [json.loads(line) for line in raw_jsonl.strip().splitlines()]
    assert any(r["record"]["message"] == "operation failed" for r in records)
