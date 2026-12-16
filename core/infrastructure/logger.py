"""
QuantBIST
Logging Infrastructure
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler

from core.config.paths import LOG_DIR
from core.infrastructure.outbox import scrub_secrets

LOG_FILE = LOG_DIR / "quantbist.log"
# Empty turns the log file off (the tests set it, so their deliberate
# failures never appear in the real logs/quantbist.log).
LOG_FILE_ENV = "QUANTBIST_LOG_FILE"
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"

_configured = False


class _SecretFreeFormatter(logging.Formatter):
    """S67: a library's own log line or traceback can hold the bot token (python-telegram-bot's InvalidToken text
    does), so the finished text of every record is scrubbed, whoever logged it."""

    def format(self, record: logging.LogRecord) -> str:
        text = scrub_secrets(super().format(record))
        # S169 A6: the configured token whatever its shape, as written and URL-encoded
        token = (os.environ.get("BOT_TOKEN") or "").strip()
        if len(token) >= 5:
            from urllib.parse import quote

            for form in {token, quote(token, safe="")}:
                text = text.replace(form, "[gizli]")
        return text


def _configure() -> None:
    global _configured

    if _configured:
        return

    level = os.getenv("LOG_LEVEL", "INFO").upper()

    root = logging.getLogger()
    root.setLevel(level)

    formatter = _SecretFreeFormatter(LOG_FORMAT)

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)

    log_file = os.getenv(LOG_FILE_ENV, str(LOG_FILE))

    if log_file:
        try:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=5_000_000,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
        except OSError:
            root.warning("Log file unavailable, logging to console only.")

    # yfinance and urllib3 are very chatty at INFO level.
    for noisy in ("yfinance", "urllib3", "httpx", "peewee"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    quiet_yfinance()

    _configured = True


def quiet_yfinance() -> None:
    """
    Hide the pandas deprecation warnings (Pandas4Warning) that yfinance's own code raises (inplace=True and
    the like): they are the library's, flood every download log and say nothing about QuantBIST. Warnings
    raised from our modules still show. yfinance adds its own 'default' filter when imported, so it is
    imported first and this filter goes in front of it.
    """

    import warnings

    try:
        import yfinance  # noqa: F401
    except Exception:  # noqa: BLE001 - no yfinance, nothing to quiet
        pass
    try:
        from pandas.errors import Pandas4Warning as category
    except ImportError:  # older pandas
        category = DeprecationWarning
    warnings.filterwarnings("ignore", category=category, module=r"yfinance(\..*)?")


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger."""

    _configure()

    return logging.getLogger(name)
