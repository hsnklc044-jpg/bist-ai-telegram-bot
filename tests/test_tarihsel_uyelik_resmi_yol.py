"""1.0 criterion (a) 3, historical index membership (KONTROL_6_TEST_ESLEMESI_2312.md, independent audit 23.12.2026):
the official research path uses point-in-time BIST 100 membership, and no test pinned it.

research_report(universe="pit") (the default) takes every stock that was ever a member (membership.ever_members,
research.py:217), not today's list, and blocks entries on the days a stock was not a member (membership_panel ->
gate -> apply_eligibility, research.py:220, 286-287). The existing research tests give ever_members and today's
list the same stocks and a panel that is True every day, so the audit's mutation (ever_members removed and the
gate made a no-op together) still passed the full suite. Here the two differ:
- today's list has R0..R5; two former members R6, R7 come only from ever_members;
- the even stocks are not members in the first half of the window.
Pinned: the former members are in the backtest, and no gated signal enters a stock on a day it was not a member.
"""

import unittest
from unittest import mock

import pandas as pd

TODAY = [f"R{i}.IS" for i in range(6)]
FORMER = ["R6.IS", "R7.IS"]
EVER = TODAY + FORMER


def _panel(index, names, **_):
    panel = pd.DataFrame(True, index=index, columns=names)
    half = index[len(index) // 2]
    for name in names:
        if int(name[1:].split(".")[0]) % 2 == 0:
            panel.loc[panel.index < half, name] = False
    return panel


class OfficialResearchUsesHistoricalMembershipTest(unittest.TestCase):
    def test_former_members_are_in_and_non_member_days_never_enter(self):
        from core.backtest import research
        from core.market import store
        from core.market.universe import BENCHMARK
        from tests.helpers import offline_market

        seen = []
        original = research.run_backtest

        def spy(frames, signals, *args, **kwargs):
            seen.append((set(frames), signals))
            return original(frames, signals, *args, **kwargs)

        with offline_market(), mock.patch("core.backtest.run.load_universe", return_value=TODAY), \
                mock.patch("core.market.membership.ever_members", return_value=EVER), \
                mock.patch("core.market.membership.membership_panel", side_effect=_panel), \
                mock.patch.object(research, "GRID", [dict(lookback=63, top_n=3, regime=False)]), \
                mock.patch.object(research, "run_backtest", side_effect=spy):
            store.update([BENCHMARK, *EVER])
            research.research_report(start="2025-06-01", positions=3, universe="pit", records=[])

        self.assertTrue(seen, "the research report ran no backtest")
        self.assertTrue(any(set(FORMER) <= frames for frames, _ in seen),
                        "former members (not on today's list) must be in the official universe")

        index = pd.DatetimeIndex(sorted(set().union(*(sig.index for _, sigs in seen for sig in sigs.values()))))
        panel = _panel(index, EVER)
        entries = 0
        for _, signals in seen:
            for symbol, sig in signals.items():
                if symbol not in panel.columns or "enter" not in sig:
                    continue
                entered = sig["enter"].fillna(False).astype(bool)
                entries += int(entered.sum())
                outside = entered & ~panel[symbol].reindex(sig.index).fillna(False).astype(bool)
                self.assertFalse(outside.any(), f"{symbol} entered on a day it was not a BIST 100 member: "
                                                f"{list(sig.index[outside][:3])}")
        self.assertGreater(entries, 0, "no entries at all: the test would prove nothing")


if __name__ == "__main__":
    unittest.main()
