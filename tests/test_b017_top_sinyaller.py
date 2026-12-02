"""B-017 (denetim 28.11.2026): the /top line had no test: not the thresholds, not what counts as valid, not the order.

`core/analytics/signals.get_top_signals` is what /top shows. Nothing ran it and nothing ran `_is_valid_signal`, so a
shifted threshold, a signal label slipping into the valid set, a different sort key or a lost `[:10]` would change what
the owner reads, with no test red. `bot/analysis.top` (the Telegram handler around it) had no test either.

Core (analyzer, preload and the universe faked, no data, no network):
  valid = a label of VALID_SIGNALS with score >= MIN_SIGNAL_SCORE and confidence >= MIN_SIGNAL_CONFIDENCE (the limit
  itself passes); order = score, then confidence, both descending; exact ties keep the universe order; at most 10; rank =
  position; one failing symbol never stops the others; preload runs once, before any analysis.
Handler: the reply says "sıralama, öneri değil" with the disclaimer, shows the neutral view labels and never the raw
BUY / STRONG BUY words; at most 10 are shown and logged; an empty result says so and logs nothing.
"""

import asyncio
from types import SimpleNamespace
from unittest import mock

import pytest

from bot import analysis
from core.analytics import signals as sig
from core.config.thresholds import MIN_SIGNAL_CONFIDENCE as MIN_CONF
from core.config.thresholds import MIN_SIGNAL_SCORE as MIN_SCORE


def result(signal="BUY", score=70, confidence=70, **extra):
    return {"signal": signal, "score": score, "confidence": confidence, "trend": "Yükseliş", **extra}


class Pipeline:
    """get_top_signals with analyze_stock, preload and load_universe replaced; `events` keeps their order."""

    def __init__(self, table):
        self.table, self.events = table, []

    def analyze(self, symbol):
        self.events.append(("analyze", symbol))
        outcome = self.table[symbol]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def run(self, symbols=None):
        with mock.patch.object(sig, "analyze_stock", self.analyze), \
                mock.patch.object(sig, "preload", lambda s: self.events.append(("preload", tuple(s)))), \
                mock.patch.object(sig, "load_universe", lambda: self.events.append(("universe", ())) or list(self.table)):
            return sig.get_top_signals(symbols)


class TestValidSignal:
    @pytest.mark.parametrize("label", sig.VALID_SIGNALS)
    def test_the_limits_themselves_pass(self, label):
        assert sig._is_valid_signal(result(label, MIN_SCORE, MIN_CONF)) is True

    @pytest.mark.parametrize("label", sig.VALID_SIGNALS)
    def test_one_below_either_threshold_fails(self, label):
        assert sig._is_valid_signal(result(label, MIN_SCORE - 1, 99)) is False
        assert sig._is_valid_signal(result(label, 99, MIN_CONF - 1)) is False

    @pytest.mark.parametrize("label", ["SELL", "STRONG SELL", "", "buy", "HOLD", "AVOID"])
    def test_negative_or_unknown_labels_never_qualify_however_high_the_numbers(self, label):
        assert sig._is_valid_signal(result(label, 100, 100)) is False

    def test_missing_fields_do_not_qualify(self):
        assert sig._is_valid_signal({"signal": "BUY"}) is False
        assert sig._is_valid_signal({"score": 90, "confidence": 90}) is False
        assert sig._is_valid_signal({}) is False

    def test_the_valid_set_is_the_four_positive_or_neutral_views(self):
        assert set(sig.VALID_SIGNALS) == {"WATCH", "BUY", "STRONG BUY", "ACCUMULATE"}


class TestGetTopSignals:
    def test_ranked_by_score_then_confidence_and_numbered_from_one(self):
        pipe = Pipeline({"A": result(score=60, confidence=90), "B": result(score=80, confidence=55),
                         "C": result(score=80, confidence=75), "D": result(score=70, confidence=70)})
        out = pipe.run()

        assert [r["symbol"] for r in out] == ["C", "B", "D", "A"]  # 80/75, 80/55, 70/70, 60/90
        assert [r["rank"] for r in out] == [1, 2, 3, 4]

    def test_exact_ties_keep_the_universe_order(self):
        pipe = Pipeline({s: result(score=75, confidence=65) for s in ("Z", "M", "A", "K")})

        assert [r["symbol"] for r in pipe.run()] == ["Z", "M", "A", "K"]  # not alphabetical, not reversed
        assert [r["symbol"] for r in pipe.run(["K", "A", "M", "Z"])] == ["K", "A", "M", "Z"]

    def test_at_most_ten_and_they_are_the_ten_best(self):
        table = {f"S{i:02d}": result(score=51 + i, confidence=60) for i in range(15)}
        out = Pipeline(table).run()

        assert len(out) == 10
        assert [r["symbol"] for r in out] == [f"S{i:02d}" for i in range(14, 4, -1)]
        assert out[-1]["score"] == 51 + 5 and [r["rank"] for r in out] == list(range(1, 11))

    def test_invalid_and_empty_results_are_left_out(self):
        table = {"OK": result(score=65, confidence=65),
                 "LOWSCORE": result(score=MIN_SCORE - 1), "LOWCONF": result(confidence=MIN_CONF - 1),
                 "SELLER": result("SELL", 99, 99), "NONE": None, "EMPTY": {}}
        out = Pipeline(table).run()

        assert [r["symbol"] for r in out] == ["OK"]

    def test_a_failing_symbol_is_skipped_logged_and_does_not_stop_the_others(self):
        table = {"A": result(score=60), "BAD": RuntimeError("Yahoo yok"), "C": result(score=90)}
        with mock.patch.object(sig.logger, "warning") as warning:
            out = Pipeline(table).run()

        assert [r["symbol"] for r in out] == ["C", "A"]
        assert warning.call_count == 1
        _, symbol, error = warning.call_args.args  # the format string, the symbol, the exception itself
        assert symbol == "BAD" and str(error) == "Yahoo yok"

    def test_preload_runs_once_with_the_symbols_before_any_analysis(self):
        pipe = Pipeline({"A": result(), "B": result()})
        pipe.run(["A", "B"])

        assert pipe.events == [("preload", ("A", "B")), ("analyze", "A"), ("analyze", "B")]

    def test_the_universe_is_loaded_only_when_no_symbols_are_given(self):
        pipe = Pipeline({"A": result(), "B": result()})
        pipe.run()
        assert [e for e in pipe.events if e[0] == "universe"] == [("universe", ())]

        pipe = Pipeline({"A": result(), "B": result()})
        pipe.run(["B"])
        assert [e for e in pipe.events if e[0] == "universe"] == []
        assert ("analyze", "A") not in pipe.events

    def test_an_empty_universe_gives_an_empty_list(self):
        assert Pipeline({}).run() == []
        assert Pipeline({"A": result()}).run([]) == []

    def test_symbol_is_filled_in_only_when_missing_and_rank_is_always_the_position(self):
        table = {"A": result(score=80, symbol="A.IS", rank=99), "B": result(score=70)}
        out = Pipeline(table).run()

        assert [r["symbol"] for r in out] == ["A.IS", "B"]  # the analyzer's own symbol is kept, a missing one is added
        assert [r["rank"] for r in out] == [1, 2]  # the analyzer's rank 99 is replaced

    def test_the_same_input_gives_the_same_answer(self):
        table = {f"S{i}": result(score=60 + i % 4, confidence=60 + i % 3) for i in range(12)}

        first = [(r["symbol"], r["rank"]) for r in Pipeline(table).run()]
        assert first == [(r["symbol"], r["rank"]) for r in Pipeline(dict(table)).run()]


def telegram(handler):
    sent = []

    async def reply_text(text, **kwargs):
        sent.append(text)

    message = SimpleNamespace(reply_text=reply_text)
    update = SimpleNamespace(message=message, effective_message=message, effective_chat=SimpleNamespace(id=42))
    asyncio.run(handler(update, SimpleNamespace(args=[])))
    return sent


def items(n, label="STRONG BUY"):
    return [dict(result(label, 90 - i, 80), symbol=f"S{i}.IS", rank=i + 1) for i in range(n)]


class TestTopHandler:
    def test_it_says_it_is_scanning_then_shows_the_ranking_as_information_not_advice(self):
        with mock.patch.object(analysis, "get_top_signals", return_value=items(3)), \
                mock.patch.object(analysis, "log_analysis") as logged:
            sent = telegram(analysis.top)

        assert sent[0] == "⏳ Hisseler taranıyor..."
        text = "\n".join(sent[1:])
        assert "sıralama, öneri değil" in text and analysis.DISCLAIMER in text
        assert text.index("S0.IS") < text.index("S1.IS") < text.index("S2.IS")
        assert logged.call_count == 3

    def test_the_reader_sees_the_neutral_view_labels_never_the_raw_buy_words(self):
        mixed = [dict(result("STRONG BUY", 90, 80), symbol="A.IS"), dict(result("BUY", 80, 80), symbol="B.IS"),
                 dict(result("WATCH", 70, 80), symbol="C.IS")]
        with mock.patch.object(analysis, "get_top_signals", return_value=mixed), mock.patch.object(analysis, "log_analysis"):
            text = "\n".join(telegram(analysis.top)[1:])

        assert "Güçlü pozitif" in text and "Pozitif" in text and "Nötr" in text
        assert "STRONG BUY" not in text and "BUY" not in text and "SELL" not in text

    def test_each_shown_item_is_logged_with_its_view_label(self):
        with mock.patch.object(analysis, "get_top_signals", return_value=items(2)), \
                mock.patch.object(analysis, "log_analysis") as logged:
            telegram(analysis.top)

        assert [c.args[0] for c in logged.call_args_list] == ["top", "top"]
        assert [c.args[1]["symbol"] for c in logged.call_args_list] == ["S0.IS", "S1.IS"]
        assert {c.args[2] for c in logged.call_args_list} == {"Güçlü pozitif"}

    def test_at_most_ten_are_shown_and_logged(self):
        with mock.patch.object(analysis, "get_top_signals", return_value=items(12)), \
                mock.patch.object(analysis, "log_analysis") as logged:
            text = "\n".join(telegram(analysis.top)[1:])

        assert logged.call_count == 10
        assert "S9.IS" in text and "S10.IS" not in text and "S11.IS" not in text

    def test_no_result_says_so_and_logs_nothing(self):
        with mock.patch.object(analysis, "get_top_signals", return_value=[]), \
                mock.patch.object(analysis, "log_analysis") as logged:
            sent = telegram(analysis.top)

        assert sent == ["⏳ Hisseler taranıyor...", "Teknik görünümü pozitif hisse bulunamadı."]
        logged.assert_not_called()
