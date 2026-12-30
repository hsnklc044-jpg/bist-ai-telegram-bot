"""
QuantBIST RC5
Watchlist Repository
"""

from __future__ import annotations

import json
import os

from core.config.paths import WATCHLIST_FILE
from core.infrastructure.exceptions import PersonalFileError
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)


# =====================================================
# CONFIG
# =====================================================


# =====================================================
# LOAD
# =====================================================

def load_watchlist() -> dict:
    """
    Load user watchlist data.
    """

    try:

        if not WATCHLIST_FILE.exists():

            logger.warning(
                "Watchlist file missing. Creating default."
            )


            WATCHLIST_FILE.parent.mkdir(
                parents=True,
                exist_ok=True,
            )


            WATCHLIST_FILE.write_text(
                "{}",
                encoding="utf-8",
            )


        try:
            text = WATCHLIST_FILE.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise PersonalFileError(WATCHLIST_FILE, "UTF-8 olarak okunamadı (başka kodlamayla kaydedilmiş)") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            # never replaced by an empty list: the next save would lose every symbol
            raise PersonalFileError(WATCHLIST_FILE, f"JSON bozuk ({exc.msg})", line=exc.lineno) from exc
        if not isinstance(data, dict):
            raise PersonalFileError(WATCHLIST_FILE, "beklenen yapı değil (kullanıcı listesi olmalı)")
        return data

    except PersonalFileError:
        logger.error("Watchlist file is damaged; left as it is.")
        raise

    except Exception as exc:

        logger.exception(
            "Watchlist loading failed."
        )

        raise exc




# =====================================================
# SAVE
# =====================================================

def save_watchlist(
    data: dict,
) -> None:
    """
    Save watchlist data.
    """

    try:

        WATCHLIST_FILE.parent.mkdir(

            parents=True,

            exist_ok=True,

        )


        # the whole new file or the old one, never half of it
        tmp = WATCHLIST_FILE.with_name(WATCHLIST_FILE.name + ".tmp")

        with tmp.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=4, ensure_ascii=False))
            fh.flush()
            os.fsync(fh.fileno())

        os.replace(tmp, WATCHLIST_FILE)


        logger.info(
            "Watchlist saved."
        )


    except Exception as exc:

        logger.exception(
            "Watchlist save failed."
        )

        raise exc



# =====================================================
# EXPORTS
# =====================================================

__all__ = [

    "load_watchlist",

    "save_watchlist",

]
