"""Z52 (merkez Z48 kararı (a) koşul 1, 10.12.2026): H1'in motoru için aylık eşit ağırlık anahtarı.

Ön kayıt 'her ay eşit ağırlık' der (B-008, K-135). Anahtar phase3'te bir parametredir, varsayılanı KAPALI
(A ucu). B ucu yalnız varsayılanı açan tek commit olur; hangi ucun hüküm sayılacağı sahibindir (18.12 paketi).
"""

import unittest
from unittest import mock

from core.backtest import phase3
from tests.test_phase3 import market


class SwitchDefaultTest(unittest.TestCase):
    def test_the_switch_exists_and_is_off_by_default(self):
        self.assertIs(phase3.REBALANCE_MONTHLY, False)

    def test_evaluate_passes_the_default_to_every_engine_run(self):
        frames, bench, eligible = market(-0.0005)
        seen = []
        real = phase3.run_backtest

        def spy(frames_, signals, config, **kw):
            seen.append(config.rebalance_monthly)
            return real(frames_, signals, config, **kw)

        with mock.patch.object(phase3, "run_backtest", spy):
            phase3.evaluate(frames, bench, eligible)
        self.assertEqual(len(seen), 3)  # two starts and the run without the five best stocks
        self.assertEqual(set(seen), {False})

    def test_evaluate_passes_the_switch_when_turned_on(self):
        frames, bench, eligible = market(-0.0005)
        seen = []
        real = phase3.run_backtest

        def spy(frames_, signals, config, **kw):
            seen.append(config.rebalance_monthly)
            return real(frames_, signals, config, **kw)

        with mock.patch.object(phase3, "run_backtest", spy):
            phase3.evaluate(frames, bench, eligible, rebalance_monthly=True)
        self.assertEqual(set(seen), {True})

    def test_judge_h1_follows_the_module_switch(self):
        calls = []

        def fake_evaluate(frames, bench, eligible, seed=0, rebalance_monthly=False):
            calls.append(rebalance_monthly)
            raise StopIteration

        with mock.patch.object(phase3, "_universe", return_value=({}, None, None)), \
                mock.patch.object(phase3, "evaluate", fake_evaluate):
            with self.assertRaises(StopIteration):
                phase3.judge_h1(None)
        self.assertEqual(calls, [phase3.REBALANCE_MONTHLY])


if __name__ == "__main__":
    unittest.main()
