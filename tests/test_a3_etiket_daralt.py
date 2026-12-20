"""merkez (05.12.2026, K-118), task 6: "bilgi (görülmüş dönem)" is for re-measurement rows that carry no official
verdict. A row with an official screening verdict gets no label, because a rejection must stay binding.

phase3 (a3) puts the label only on the H1 rows whose verdict is D1_VERDICT (the D1 row, `pending`; B1 = 1) and on the
original universe's information row (`extra`); the report's label line comes only with the pending H1 block. An
official H1 verdict row (written once the owner answers madde 8) and the H2/H3 rows, which carry the official
screening verdict, get none. Today's H1 output is unchanged: both H1 rows are pending and keep the label.
Synthetic candles only (the S104 two-universe market): no network, no real data."""

from __future__ import annotations

from core.backtest import phase3, research, run
from tests.test_s104_d1_iki_evren import _Market

SEEN = "bilgi (görülmüş dönem)"
LINE = f"Sonuç türü: {SEEN}: ölçülen dönem holdout başlangıcından ({run.HOLDOUT_START:%d.%m.%Y}) önce."


class OfficialRowsTest(_Market):
    def test_an_official_h1_verdict_row_and_report_have_no_label(self):
        frames, _, eligible = research._universe("pit")
        result = phase3.evaluate(frames, self.bench, eligible)
        row = phase3.records(result)[0]  # neither pending nor extra: the official verdict once madde 8 is answered
        self.assertNotIn(row["verdict"], (phase3.D1_VERDICT, phase3.INFO_VERDICT))
        self.assertEqual(row.get("label", ""), "")
        text = phase3.report(result)
        self.assertNotIn(SEEN, text)
        self.assertIn("KARAR: ", text)

    def test_the_h2_and_h3_rows_carry_their_official_verdict_and_no_label(self):
        for rule in (phase3.H2, phase3.H3):
            with self.subTest(rule=rule.name):
                rows = phase3.index_records(phase3.evaluate_index(rule, self.bench, None, None))
                self.assertEqual(len(rows), 2)  # policy-rate cash and the strict one
                self.assertEqual([r.get("label", "") for r in rows], ["", ""])
                self.assertFalse({phase3.D1_VERDICT, phase3.INFO_VERDICT} & {r["verdict"] for r in rows})


class PendingRowsTest(_Market):
    def test_today_both_h1_rows_are_pending_and_keep_the_label_and_the_line(self):
        text, rows = phase3.judge_h1(self.bench)
        self.assertEqual([r["verdict"] for r in rows], [phase3.D1_VERDICT, phase3.INFO_VERDICT])  # D1, original
        self.assertEqual([r.get("label") for r in rows], [SEEN, SEEN])
        lines = text.splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith("Evren:"))
        self.assertEqual(lines[at + 1], LINE)
        self.assertEqual(text.count(LINE), 1)
