"""B1 = 1 (owner, 18.12.2026 22:56, K-143 (3); installation approved 19.12.2026 22:33:58, K-148 (2)).

"a3'ün H1 satırları düzeltilmiş evrenden (D1) çıkar; özgün evren 'ileriye bakış içerir' etiketli, hükümsüz bilgi
satırıdır." A4 "hayır": a3's official H1 verdict of 27.10.2026 stays RED; B1 only sets the universe and the form of
the information rows. So judge_h1 no longer says it awaits the owner (the old PENDING_VERDICT): the D1 row is the H1
row and its KARAR line says the official verdict stays RED and that this run gives no new verdict; the original
universe's row keeps its look-ahead label, has no KARAR line, and its history row's verdict is an information-row
verdict (INFO_VERDICT), not a verdict of its own. Criteria and thresholds do not change.

Synthetic candles only (the S104 market: no network, no real data, no measurement).
"""

from __future__ import annotations

from core.backtest import phase3
from tests.test_s104_d1_iki_evren import D1, ORIGINAL, _Market


class B1Test(_Market):
    def test_a3_h1_rows_come_from_the_d1_universe_and_the_original_is_labelled_lookahead(self):
        seen = self.spy(phase3, "evaluate")
        text, rows = phase3.judge_h1(self.bench)
        self.assertEqual(seen, [D1, ORIGINAL])  # the D1 row first
        self.assertEqual([r["strategy"] for r in rows],
                         [phase3.NAME + phase3.D1_SUFFIX, phase3.NAME + phase3.ORIGINAL_SUFFIX])
        self.assertEqual([r["verdict"] for r in rows], [phase3.D1_VERDICT, phase3.INFO_VERDICT])
        self.assertIn("27.10.2026", phase3.D1_VERDICT)
        self.assertIn("RED", phase3.D1_VERDICT)
        self.assertIn("ileriye bakış içerir", phase3.INFO_VERDICT)
        self.assertIn("ileriye bakış içerir", phase3.ORIGINAL_SUFFIX)
        self.assertNotIn("bekliyor", text)  # the owner has decided: nothing says it awaits the decision
        self.assertFalse(any("bekliyor" in r["verdict"] for r in rows))
        d1, original = text.split(phase3.NAME + phase3.ORIGINAL_SUFFIX)
        self.assertEqual(text.count("KARAR:"), 1)
        self.assertIn("KARAR: " + phase3.D1_VERDICT, d1)
        self.assertNotIn("KARAR: kabul", text)
        self.assertNotIn("KARAR:", original)
        self.assertIn("ileriye bakış içerir", original)

    def test_the_pending_verdict_is_gone(self):
        self.assertFalse(hasattr(phase3, "PENDING_VERDICT"))
