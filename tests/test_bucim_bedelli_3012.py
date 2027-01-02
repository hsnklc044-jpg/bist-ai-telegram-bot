"""S229: BUCIM 10.12.2026, bonus and rights issue on one day (KAP 1706661). Yahoo adjusted the bonus only; the stored
candles below are the ones of 09.12 and 10.12.2026. Without the row the rights issue looks like a -17% session.

The updater tests a release with the live data folder copied over it (scripts/guncelle.py), so there
data/corporate_actions.csv is still the old file, without this row. The price test therefore carries the action itself;
the row is required in every git checkout (CI, worktree) and may only be missing in that copy, which has no .git."""

from datetime import date

import pandas as pd

from core.config.paths import ROOT_DIR
from core.market.corrections import SESSION_LIMIT, CorporateAction, clean, load_corporate_actions

ROW = CorporateAction(symbol="BUCIM.IS", ex_date=date(2026, 12, 10), kind="rights", ratio=0.5, price=1.0,
                      source="https://www.kap.org.tr/tr/Bildirim/1706661")


def stored() -> pd.DataFrame:
    return pd.DataFrame({"open": [1.95, 1.63], "high": [1.97, 1.63], "low": [1.935, 1.57], "close": [1.955, 1.60],
                         "volume": [8937932.0, 26128285.0]}, index=pd.to_datetime(["2026-12-09", "2026-12-10"]))


def test_the_rights_issue_no_longer_looks_like_a_fall():
    df = clean(stored(), "BUCIM.IS", [ROW])
    before = df["close"].iloc[0]
    assert abs(before - (1.955 + 0.5) / 1.5) < 1e-6  # the theoretical price after the rights issue
    assert abs(df["open"].iloc[1] / before - 1) < 0.01
    assert abs(df["close"].iloc[1] / before - 1) <= SESSION_LIMIT
    assert list(df.iloc[1]) == list(stored().iloc[1])  # the prices from the day itself on stay as stored


def test_the_row_names_its_official_source():
    rows = [(a.ex_date, a.kind, a.ratio, a.price, a.source) for a in load_corporate_actions() if a.symbol == "BUCIM.IS"]
    expected = [(ROW.ex_date, ROW.kind, ROW.ratio, ROW.price, ROW.source)]
    if (ROOT_DIR / ".git").exists():
        assert rows == expected
    else:  # the updater's trial copy: the live file may not have the row yet, but a wrong row never passes
        assert rows in ([], expected)
