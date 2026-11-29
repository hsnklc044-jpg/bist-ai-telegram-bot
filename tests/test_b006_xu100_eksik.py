"""
Audit B-006 / K-129: on 25 December the stocks have the day's candle but XU100 has none.

The expected session (calendar) is then the report day and the screen's latest close when at least
98% of the scanned stocks have it; XU100 is filled with its previous close and the missing candle
is said in the answer.
"""

from datetime import date, datetime
from types import SimpleNamespace
from unittest import mock

import pandas as pd
import pytest

from core.market.calendar import ISTANBUL
from core.market.universe import BENCHMARK
from core.reports import daily
from core.screen import command, engine
from core.screen.language import parse
from tests.helpers import make_ohlcv

NOW = datetime(2026, 12, 25, 20, 0, tzinfo=ISTANBUL)
DAY, BEFORE = date(2026, 12, 25), date(2026, 12, 24)
STOCKS = [f"S{i:03d}.IS" for i in range(100)]


def market(without_day: int = 0, bench_end: date = BEFORE):
    """100 stocks with a 25.12 candle (the first `without_day` stop at 24.12) and XU100 up to `bench_end`."""

    frames = {s: make_ohlcv(rows=260, seed=i, end=str(BEFORE if i < without_day else DAY))
              for i, s in enumerate(STOCKS)}
    return frames, make_ohlcv(rows=260, seed=999, end=str(bench_end))


@pytest.fixture(autouse=True)
def _on_the_evening_of_25_december():
    """The calendar sees 25.12.2026 at 20:00, a Friday session."""

    with mock.patch("core.market.calendar.now_istanbul", return_value=NOW):
        yield


def _bars(frames, bench):
    return mock.patch.object(daily, "adjusted_bars",
                             side_effect=lambda s: bench if s == BENCHMARK else frames.get(s, pd.DataFrame()))


def _paths(tmp_path):
    return daily.Paths(tmp_path / "ledger.csv", tmp_path / "orders.csv", tmp_path / "alerts.csv",
                       tmp_path / "equity.csv")


def _report(tmp_path, frames, bench):
    with _bars(frames, bench):
        return daily.build_daily(_paths(tmp_path), STOCKS)


def _screen(frames, bench):
    return engine.run(parse("kapanis>0 ele=hayir"), frames, bench, set(), actions=[])


def test_report_day_is_the_expected_session(tmp_path):
    result = _report(tmp_path, *market())

    assert result.day == DAY
    assert "XU100 eksik" in result.text
    assert "Güncel olmayan" not in result.text


def test_report_is_sent_although_the_day_before_went_out(tmp_path):
    frames, bench = market()
    build = daily.build_daily
    settings = SimpleNamespace(bot_token="x", chat_id=1)
    sent = []
    with _bars(frames, bench), \
            mock.patch.object(daily, "build_daily", side_effect=lambda: build(_paths(tmp_path), STOCKS)), \
            mock.patch.object(daily, "already_sent", side_effect=lambda d: d == BEFORE), \
            mock.patch.object(daily, "now_istanbul", return_value=NOW), \
            mock.patch.object(daily, "_record_scores", return_value=""), \
            mock.patch.object(daily, "_with_weekly_line", side_effect=lambda t, d: t), \
            mock.patch.object(daily, "_alarm_hits", return_value=([], "")), \
            mock.patch.object(daily, "_official_reminder", return_value=""), \
            mock.patch.object(daily, "_with_backup_line", side_effect=lambda t: t), \
            mock.patch.object(daily, "_with_health_warnings", side_effect=lambda t: t), \
            mock.patch.object(daily, "_mark_alarms"), \
            mock.patch.object(daily, "_screen_subscriptions"), \
            mock.patch.object(daily, "_record_levels"), \
            mock.patch.object(daily, "_record_scenarios"), \
            mock.patch.object(daily, "_refresh_scenario_cards"), \
            mock.patch.object(daily, "_signal_book"), \
            mock.patch.object(daily, "_first_source_connection"), \
            mock.patch("core.infrastructure.settings.require_bot_settings", return_value=settings), \
            mock.patch.object(daily, "send_telegram", side_effect=lambda text, *a, **k: sent.append(text)):
        result = daily._run_locked(SimpleNamespace(no_update=True, send=True, force=False))

    assert (result.status, result.day) == ("sent", DAY)
    assert "XU100 eksik" in sent[0]


def test_screen_scans_every_stock_and_says_it():
    result = _screen(*market())

    assert (result.day, result.scanned, result.missing) == (DAY, len(STOCKS), [])
    assert "XU100 eksik" in command.format_result(result, None)


def test_98_percent_is_enough_and_the_rest_are_named():
    result = _screen(*market(without_day=2))

    assert (result.day, result.scanned) == (DAY, 98)
    assert [why for _, why in result.missing] == ["son kapanış 24.12"] * 2


def test_under_98_percent_the_day_stays(tmp_path):
    frames, bench = market(without_day=3)

    assert _screen(frames, bench).day == BEFORE
    report = _report(tmp_path, frames, bench)
    assert report.day == BEFORE
    assert "XU100 eksik" not in report.text


def test_nothing_changes_when_xu100_has_the_day(tmp_path):
    frames, bench = market(bench_end=DAY)

    result = _screen(frames, bench)
    assert result.day == DAY
    assert "XU100 eksik" not in command.format_result(result, None)
    assert "XU100 eksik" not in _report(tmp_path, frames, bench).text
