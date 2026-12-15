import sys
from pathlib import Path

from loguru import logger


def configure_logging(
    jsonl_path: Path | None = None, level: str = "INFO"
) -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        backtrace=True,
        diagnose=False,
    )
    if jsonl_path is not None:
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            jsonl_path,
            level=level,
            serialize=True,
            backtrace=True,
            diagnose=False,
        )
