"""S229: BUCIM 10.12.2026, bonus and rights issue on one day (KAP 1706661). Yahoo adjusted the bonus only; the stored
candles below are the ones of 09.12 and 10.12.2026. Without the row the rights issue looks like a -17% session."""

from datetime import date

import pandas as pd

from core.market.corrections import SESSION_LIMIT, clean, load_corporate_actions


def stored() -> pd.DataFrame:
    return pd.DataFrame({"open": [1.95, 1.63], "high": [1.97, 1.63], "low": [1.935, 1.57], "close": [1.955, 1.60],
                         "volume": [8937932.0, 26128285.0]}, index=pd.to_datetime(["2026-12-09", "2026-12-10"]))


def test_the_rights_issue_no_longer_looks_like_a_fall():
    df = clean(stored(), "BUCIM.IS")
    before = df["close"].iloc[0]
    assert abs(before - (1.955 + 0.5) / 1.5) < 1e-6  # the theoretical price after the rights issue
    assert abs(df["open"].iloc[1] / before - 1) < 0.01
    assert abs(df["close"].iloc[1] / before - 1) <= SESSION_LIMIT
    assert list(df.iloc[1]) == list(stored().iloc[1])  # the prices from the day itself on stay as stored


def test_the_row_names_its_official_source():
    [action] = [a for a in load_corporate_actions() if a.symbol == "BUCIM.IS" and a.ex_date == date(2026, 12, 10)]
    assert (action.kind, action.ratio, action.price) == ("rights", 0.5, 1.0)
    assert action.source == "https://www.kap.org.tr/tr/Bildirim/1706661"
