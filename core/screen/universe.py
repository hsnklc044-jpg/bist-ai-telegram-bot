"""
QuantBIST
Which stocks a /tara query scans: evren=bist100 (data/universe.csv, the current list),
evren=bist30 (data/bist30_uyelik.csv, the index members of the day; DECISIONS K-157) or evren=izleme
(the user's watchlist). Also the stocks whose prices wait for a correction: the second source
differs (research-results crosscheck/latest.json), read at most once an hour.
"""

from __future__ import annotations

import time
from pathlib import Path

from core.config.paths import DATA_DIR
from core.screen.language import ScreenError

BIST30_FILE = DATA_DIR / "bist30_uyelik.csv"
BIST30_SIZE = 30
SUSPECTS_TTL = 3600
_suspects: dict = {}

LABELS = {"bist100": "BIST 100 (güncel üyelik)", "bist30": "BIST 30 (güncel üyelik)", "izleme": "izleme listesi",
          "quantbist": "QuantBIST evreni"}


def symbols(universe: str, chat_id=None, bist30_path: Path | None = None, today=None) -> list[str]:
    """bist100 = today's official membership (data/bist100_stable.csv + changes, the history
    card's own source); quantbist = data/universe.csv, the report's list (DECISIONS K-36)."""

    if universe == "bist100":
        from core.market.calendar import now_istanbul
        from core.market.membership import members_on

        return sorted(f"{code}.IS" for code in members_on(today or now_istanbul().date()))
    if universe == "quantbist":
        from core.market.universe import load_universe

        return load_universe()
    if universe == "bist30":
        path = Path(bist30_path or BIST30_FILE)
        if not path.exists():
            raise ScreenError("BIST 30 listesi henüz sistemde yok (kaynağıyla eklenecek). Şimdilik evren=bist100 "
                              "ya da evren=izleme kullanın.")
        from core.market.calendar import now_istanbul
        from core.market.membership import dynamic_members, load_changes

        members = dynamic_members(load_changes(path), today or now_istanbul().date())
        if len(members) != BIST30_SIZE:
            raise ScreenError(f"BIST 30 üyelik kaydı bu gün için {len(members)} hisse veriyor ({BIST30_SIZE} "
                              "olmalı). Şimdilik evren=bist100 ya da evren=izleme kullanın.")
        return sorted(f"{code}.IS" for code in members)
    from core.watchlist.service import get_watchlist

    found = get_watchlist(chat_id) if chat_id is not None else get_watchlist()
    if not found:
        raise ScreenError("İzleme listen boş. /watchadd THYAO ile hisse ekle ya da evren=bist100 kullan.")
    return [f"{s.strip().upper().removesuffix('.IS')}.IS" for s in found]


def suspects(fetch=None, now: float | None = None) -> set[str]:
    """Codes whose closes differ from the second source (empty when the summary cannot be read)."""

    now = time.time() if now is None else now
    if _suspects and now - _suspects["at"] < SUSPECTS_TTL:
        return _suspects["codes"]
    from core.reports import slo

    data = (fetch or slo.fetch_accuracy)()
    codes = set(data.get("differing", [])) if isinstance(data, dict) else set()
    _suspects.update(at=now, codes=codes)
    return codes


__all__ = ["BIST30_FILE", "LABELS", "suspects", "symbols"]
