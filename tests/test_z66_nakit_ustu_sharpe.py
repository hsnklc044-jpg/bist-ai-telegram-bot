"""Z66 (1), Z21 answer 8 (KARARLAR 28): the Sharpe above cash and the corrected DSR. With a cash model a strategy
that only sits in cash must not look skilful.

Scope fix (merkez 15.12.2026 23:59, K-134 "ek satır; resmî değer değişmez"): the official "sharpe" and the
walk-forward choice stay raw; the Sharpe above cash is the extra key "sharpe_excess"; only the corrected DSR line is
above cash, the old overfit line is raw (tests/test_k134_ek_satir.py). The tests below were moved to those keys.

rf on day t is the cash model's growth from the previous close to t's close (the same rule the engine uses for
idle cash). Without a cash model nothing changes (rf = 0).
"""

import inspect

import numpy as np
import pandas as pd
import pytest

from core.backtest import overfit, research
from core.backtest.cash import FixedRate, daily_returns
from core.backtest.engine import TRADING_DAYS, BacktestConfig, compute_metrics, run_backtest
from core.backtest.walkforward import walk_forward
from core.strategy.rules import momentum_signals
from tests.helpers import make_ohlcv

CASH = FixedRate(0.40)


def _equity(seed=1, days=300, drift=0.0015):
    idx = pd.bdate_range("2024-01-02", periods=days)
    rng = np.random.default_rng(seed)
    return pd.Series(100_000 * np.cumprod(1 + drift + rng.normal(0, 0.01, days)), index=idx)


def _excess_sharpe(equity, cash):
    r = equity.pct_change().dropna()
    x = r - daily_returns(cash, equity.index).reindex(r.index)
    return x.mean() / x.std() * np.sqrt(TRADING_DAYS)


def test_daily_cash_return_is_growth_from_previous_close():
    idx = pd.DatetimeIndex(["2025-01-03", "2025-01-06", "2025-01-07"])  # Fri, Mon, Tue
    rf = daily_returns(CASH, idx)
    assert rf.iloc[0] == 0.0
    assert rf.iloc[1] == pytest.approx((1 + 0.40 / 365) ** 3 - 1)  # weekend earns three days
    assert rf.iloc[2] == pytest.approx(0.40 / 365)


def test_sharpe_is_measured_above_cash():
    eq = _equity()
    m = compute_metrics(eq, cash=CASH)
    assert m["sharpe_excess"] == pytest.approx(_excess_sharpe(eq, CASH))
    assert m["sharpe_excess"] < m["sharpe"] == pytest.approx(compute_metrics(eq)["sharpe"])


def test_without_a_cash_model_the_sharpe_is_unchanged():
    eq = _equity()
    r = eq.pct_change().dropna()
    assert compute_metrics(eq)["sharpe"] == pytest.approx(r.mean() / r.std() * np.sqrt(TRADING_DAYS))


def test_money_left_in_cash_has_no_excess_sharpe():
    """Never buys: equity is cash plus interest. Raw Sharpe would be huge (steady growth, tiny noise)."""
    frames = {"A": make_ohlcv(rows=120, seed=3, drift=0.0, vol=0.01)}
    idx = frames["A"].index
    never = {"A": pd.DataFrame({"enter": False, "exit": False, "rank": 0.0}, index=idx)}
    res = run_backtest(frames, never, BacktestConfig(cash=CASH, commission=0, slippage=0))
    assert res.metrics["sharpe_excess"] == pytest.approx(0.0, abs=1e-6)


def test_the_engine_reports_the_sharpe_above_cash():
    frames = {f"S{i}": make_ohlcv(rows=300, seed=i, drift=0.002 * i, vol=0.01) for i in range(4)}
    res = run_backtest(frames, momentum_signals(frames, lookback=63, top_n=2),
                       BacktestConfig(max_positions=2, cash=CASH))
    assert res.metrics["sharpe_excess"] == pytest.approx(_excess_sharpe(res.equity, CASH))


def test_walk_forward_extra_key_is_above_cash_and_the_choice_is_raw():
    frames = {f"S{i}": make_ohlcv(rows=700, seed=i, drift=0.003 * i, vol=0.003) for i in range(6)}
    start = frames["S0"].index[400]
    wf = walk_forward(frames, lambda p: momentum_signals(frames, lookback=p["lookback"], top_n=p["top_n"]),
                      [dict(lookback=63, top_n=2), dict(lookback=126, top_n=3)], BacktestConfig(cash=CASH),
                      start=start.date().isoformat(), train_months=12, test_months=3)
    assert wf.metrics["sharpe_excess"] == pytest.approx(_excess_sharpe(wf.equity, CASH))
    for step in wf.steps:  # the choice uses the raw training Sharpe (K-134)
        train = run_backtest(frames, momentum_signals(frames, **step.params),
                             BacktestConfig(max_positions=step.params["top_n"], cash=CASH),
                             start=step.train_start, end=step.test_start - pd.Timedelta(days=1))
        assert step.train_sharpe == pytest.approx(train.metrics["sharpe"])
        assert train.metrics["sharpe_excess"] == pytest.approx(_excess_sharpe(train.equity, CASH))
        assert train.metrics["sharpe"] > train.metrics["sharpe_excess"]


def test_dsr_and_pbo_use_returns_above_cash():
    eqs = {f"s{i}": _equity(seed=i, drift=0.001 * i) for i in range(4)}
    raw = overfit.returns_matrix(eqs)
    above = overfit.returns_matrix(eqs, cash=CASH)
    rf = daily_returns(CASH, eqs["s0"].index).reindex(raw.index)
    pd.testing.assert_frame_equal(above, raw.sub(rf, axis=0))
    assert overfit.report_line(eqs, cash=CASH) != overfit.report_line(eqs)
    assert overfit.corrected_line(eqs, 18, 8, cash=CASH) != overfit.corrected_line(eqs, 18, 8)


def test_the_research_report_passes_its_cash_model_to_the_corrected_dsr_only():
    src = inspect.getsource(research)
    assert "overfit.report_line({name: equity for name, equity, _ in rows[:tested]})," in src
    assert "registered, len(GRID), why, cash=cash)" in src
