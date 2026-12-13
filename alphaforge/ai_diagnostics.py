"""Bounded local processing journal; no image data is recorded."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .storage import DATA

LOG_PATH = DATA / "ai_processing.log"
logger = logging.getLogger("alphaforge.ai_diagnostics")
logger.setLevel(logging.INFO)
logger.propagate = False
try:
    handler = RotatingFileHandler(LOG_PATH, maxBytes=1024 * 1024, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.addHandler(handler)
except OSError:
    logger.addHandler(logging.NullHandler())


def record_event(path: str, stage: str, detail: str) -> None:
    logger.info("%s | %s | %s", Path(path).name, stage, detail)
