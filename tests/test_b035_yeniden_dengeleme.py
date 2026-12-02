"""B-035 / K-135: the accounting invariants also hold with monthly rebalancing switched on.

`tests/test_b035_muhasebe_degismezleri.py` pins that the engine's books add up (equity change = sum of trade profits plus
the liquidation cost of what is still open, cash never negative, no leverage). D3 (audit B-008, K-135) adds
`BacktestConfig.rebalance_monthly`: on the first session of each month every held position is resized to one slot, sales
first, purchases cut to the cash there is, partial sales written as their own trades. That is new accounting, so the
same invariants are run against it, with several settings and several markets.

This file is written for the branch that has the option and skips on one that has not (the test package branch is
based on a commit before D3). Stacked on D3 it runs by itself; nothing needs to be edited then.

Checked on the stacked branch (02.12.2026) by breaking the rebalance three ways (no cash debit on a purchase, no cash credit
on a sale, no scaling to the cash there is): each turned all 18 invariant tests red. The rebalance really trades: 16 to 30
rebalance sales per run, and the final equity differs from the run with the option off.
"""

import itertools

import pandas as pd
import pytest

from core.backtest.engine import BacktestConfig, run_backtest
from tests.test_b035_muhasebe_degismezleri import momentum_rule, profit, random_market

pytestmark = pytest.mark.skipif(
    "rebalance_monthly" not in getattr(BacktestConfig, "__dataclass_fields__", {}),
    reason="BacktestConfig has no rebalance_monthly yet (D3, K-135)",
)

SETTINGS = {
    "default": {},
    "atr_stop": {"atr_stop": 2.0},
    "time_exit": {"max_holding_days": 15},
    "three_slots_dear": {"max_positions": 3, "commission": 0.002, "slippage": 0.001},
    "volume_cap": {"max_volume_share": 0.02},
    "two_slots": {"max_positions": 2},
}
MARKETS = {0: 100, 1: 200, 2: 300}  # seed offset -> first seed of the random market


def market(offset):
    frames = random_market(symbols=6, rows=400)
    if offset:  # a different set of walks, same size
        from tests.helpers import make_ohlcv

        frames = {f"S{i}": make_ohlcv(rows=400, seed=offset + i, drift=0.0005, vol=0.02) for i in range(6)}
    return frames


def run(setting, offset, rebalance=True):
    config = BacktestConfig(rebalance_monthly=rebalance, **SETTINGS[setting])
    return config, run_backtest(market(offset), momentum_rule, config)


@pytest.mark.parametrize("setting,offset", list(itertools.product(SETTINGS, MARKETS.values())))
def test_books_add_up_cash_stays_positive_and_shares_stay_positive(setting, offset):
    config, result = run(setting, offset)
    cost = config.commission + config.slippage
    liquidation = sum(t.shares * t.exit_price * cost / (1 - cost) for t in result.trades if t.exit_reason == "end")
    gap = result.equity.iloc[-1] - config.initial_capital - (sum(profit(t) for t in result.trades) + liquidation)

    assert result.trades
    assert abs(gap) < 1e-6, f"books do not add up, gap {gap:.8f}"
    assert result.exposure.max() <= 1 + 1e-9  # cash = equity * (1 - exposure) never negative
    assert result.exposure.min() >= -1e-9 and (result.equity > 0).all()
    assert all(t.shares > 0 for t in result.trades)


@pytest.mark.parametrize("setting", ["default", "three_slots_dear", "volume_cap"])
def test_the_rebalance_really_trades_and_only_on_the_first_session_of_a_month(setting):
    config, result = run(setting, MARKETS[0])
    sales = [t for t in result.trades if t.exit_reason == "rebalance"]
    _, off = run(setting, MARKETS[0], rebalance=False)

    assert len(sales) >= 5  # not a vacuous pass
    calendar = pd.DatetimeIndex(result.equity.index)
    first_sessions = {d for prev, d in zip(calendar[:-1], calendar[1:], strict=True) if d.month != prev.month}
    assert {t.exit_date for t in sales} <= first_sessions
    assert result.equity.iloc[-1] != off.equity.iloc[-1]


def test_off_by_default_nothing_changes():
    frames = market(MARKETS[0])
    plain = run_backtest(frames, momentum_rule, BacktestConfig())
    explicit = run_backtest(frames, momentum_rule, BacktestConfig(rebalance_monthly=False))

    assert not BacktestConfig().rebalance_monthly
    assert plain.equity.equals(explicit.equity) and len(plain.trades) == len(explicit.trades)
    assert all(t.exit_reason != "rebalance" for t in plain.trades)
