"""
Outside monitoring (Healthchecks.io; user decision 27.10.2026). The ping addresses are secrets
in .env; without them nothing is sent. A ping never stops the report or the bot, and the
address never appears in a log or in verify_report.txt.
"""

import logging
import socket
import ssl
import unittest
from types import SimpleNamespace
from unittest import mock

from core.infrastructure import ping

URL = "https://hc-ping.com/1234abcd-gizli-adres"


class PingTest(unittest.TestCase):
    def test_no_address_sends_nothing(self):
        get = mock.Mock()
        self.assertFalse(ping.ping("", get=get))
        get.assert_not_called()

    def test_success_and_fail(self):
        get = mock.Mock(return_value=SimpleNamespace(status_code=200))
        self.assertTrue(ping.ping(URL, get=get))
        self.assertTrue(ping.ping(URL, fail=True, get=get))
        self.assertEqual([c.args[0] for c in get.call_args_list], [URL, URL + "/fail"])

    def test_network_error_is_swallowed_and_the_address_is_not_logged(self):
        get = mock.Mock(side_effect=OSError("ağ yok " + URL))
        with self.assertLogs("core.infrastructure.ping", level=logging.WARNING) as logs:
            self.assertFalse(ping.ping(URL, get=get))
        self.assertNotIn("1234abcd", "\n".join(logs.output))


class NoRealPingInTestsTest(unittest.TestCase):
    def test_the_default_getter_is_offline_during_tests(self):
        with self.assertLogs("core.infrastructure.ping", level=logging.WARNING):
            self.assertFalse(ping.ping(URL))  # conftest: no network


class DailyReportPingTest(unittest.TestCase):
    def run_main(self, outcome):
        from core.reports import daily

        result = daily.DailyResult(day=__import__("datetime").date(2026, 10, 23), text="rapor", status=outcome)
        calls = []
        with mock.patch.dict("os.environ", {"HC_REPORT_URL": URL}), \
                mock.patch.object(daily, "_run", return_value=result), \
                mock.patch.object(daily.ping, "ping", side_effect=lambda url, fail=False, **k: calls.append((url, fail))):
            daily.main(["--send"])
        return calls

    def test_sent_skipped_and_holiday_are_success(self):
        for outcome in ("sent", "skipped", "holiday"):
            with self.subTest(outcome):
                self.assertEqual(self.run_main(outcome), [(URL, False)])

    def test_no_new_data_is_a_failure(self):
        self.assertEqual(self.run_main("stale"), [(URL, True)])

    def test_error_is_a_failure(self):
        from core.reports import daily

        calls = []
        with mock.patch.dict("os.environ", {"HC_REPORT_URL": URL}), \
                mock.patch.object(daily, "_run", side_effect=RuntimeError("bozuk")), \
                mock.patch.object(daily, "_notify_failure"), \
                mock.patch.object(daily.ping, "ping", side_effect=lambda url, fail=False, **k: calls.append((url, fail))):
            self.assertEqual(daily.main(["--send"]), 1)
        self.assertEqual(calls, [(URL, True)])

    def test_print_only_run_does_not_ping(self):
        from core.reports import daily

        result = daily.DailyResult(day=__import__("datetime").date(2026, 10, 23), text="rapor")
        with mock.patch.dict("os.environ", {"HC_REPORT_URL": URL}), \
                mock.patch.object(daily, "_run", return_value=result), \
                mock.patch.object(daily.ping, "ping") as sent:
            daily.main([])
        sent.assert_not_called()


class BotHeartbeatPingTest(unittest.TestCase):
    def test_heartbeat_also_pings(self):
        import asyncio

        from bot import scheduler

        with mock.patch.dict("os.environ", {"HC_BOT_URL": URL}), \
                mock.patch("core.reports.health.write_heartbeat"), \
                mock.patch.object(ping, "ping") as sent:
            asyncio.run(scheduler.heartbeat_job(SimpleNamespace()))
        sent.assert_called_once_with(URL, name=ping.BOT_ENV)  # the outcome is kept for /durum


class RedactTest(unittest.TestCase):
    def test_ping_addresses_are_hidden_in_the_install_proof(self):
        from core.reports import verify

        with mock.patch.dict("os.environ", {"HC_REPORT_URL": URL, "HC_BOT_URL": URL + "-bot"}):
            text = verify.redact(f"adres {URL} ve {URL}-bot")
        self.assertNotIn("1234abcd", text)


class AddressTypoTest(unittest.TestCase):
    """PC 27.10: the .env lines first kept the example text "<… kod>", then a space after ".com/".
    Healthchecks answered HTTP 400 and only a manual look found why. The address is never shown."""

    def test_spaces_inside_the_address_are_dropped(self):
        with mock.patch.dict("os.environ", {"HC_BOT_URL": " https://hc-ping.com/ 1234abcd-gizli "}):
            self.assertEqual(ping.address("HC_BOT_URL"), "https://hc-ping.com/1234abcd-gizli")
            self.assertIsNone(ping.address_problem("HC_BOT_URL"))

    def test_example_text_and_wrong_shapes_are_named_without_the_address(self):
        cases = {
            "https://hc-ping.com/<QuantBIST bot satırındaki kod>": "örnek metin",
            "hc-ping.com/1234abcd-gizli": "https://",
            "https://hc-ping.com/": "kod yok",
        }
        for value, words in cases.items():
            with self.subTest(value), mock.patch.dict("os.environ", {"HC_BOT_URL": value}):
                problem = ping.address_problem("HC_BOT_URL")
                self.assertIn(words, problem)
                self.assertNotIn("hc-ping.com", problem)

    def test_durum_says_which_line_is_malformed(self):
        from datetime import datetime

        from core.market.calendar import ISTANBUL
        from core.reports import health

        env = {"HC_REPORT_URL": URL, "HC_BOT_URL": "https://hc-ping.com/<kod>"}
        with mock.patch.dict("os.environ", env):
            check = health.monitoring_check(datetime(2026, 10, 28, 21, 0, tzinfo=ISTANBUL))
        self.assertEqual(check.state, health.WARN)
        self.assertIn("HC_BOT_URL", check.text)
        self.assertIn("örnek metin", check.text)
        self.assertNotIn("hc-ping.com", check.text)


class ConcurrentStateWriteTest(unittest.TestCase):
    """Öz-denetim 1, Ö3: the bot and the report task both write logs/monitoring.json through a
    temporary file; with one shared name a concurrent writer could make the other's save fail."""

    def test_a_leftover_shared_temp_name_does_not_block_the_save(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "monitoring.json"
            state.with_suffix(".tmp").mkdir()  # the old shared name, held by "another process"
            get = mock.Mock(return_value=SimpleNamespace(status_code=200))
            ping.ping(URL, get=get, name=ping.BOT_ENV, state_path=state)
            self.assertIn(ping.BOT_ENV, ping.last_pings(state))


if __name__ == "__main__":
    unittest.main()


class MonitoringStatusTest(unittest.TestCase):
    """/durum shows whether outside monitoring is set up and whether the last pings arrived,
    never the address itself."""

    def setUp(self):
        import tempfile
        from pathlib import Path

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "monitoring.json"
        from datetime import datetime

        from core.market.calendar import ISTANBUL

        self.now = datetime(2026, 10, 28, 21, 0, tzinfo=ISTANBUL)

    def check(self, env, pings=()):
        from core.reports import health

        with mock.patch.dict("os.environ", env, clear=False):
            for name, at, ok in pings:
                get = mock.Mock(return_value=SimpleNamespace(status_code=200 if ok else 500))
                ping.ping(URL, get=get, name=name, state_path=self.state, now=at)
            return health.monitoring_check(self.now, self.state)

    def test_ping_records_the_result_without_the_address(self):
        get = mock.Mock(return_value=SimpleNamespace(status_code=200))
        ping.ping(URL, fail=True, get=get, name=ping.REPORT_ENV, state_path=self.state, now=self.now)
        text = self.state.read_text(encoding="utf-8")
        self.assertIn('"fail": true', text)
        self.assertNotIn("1234abcd", text)

    def test_not_set_up_is_information_not_a_problem(self):
        from core.reports import health

        c = self.check({ping.REPORT_ENV: "", ping.BOT_ENV: ""})
        self.assertEqual(c.state, health.INFO)
        self.assertIn("kurulmadı", c.text)

    def test_both_set_and_recent_pings_arrived(self):
        from datetime import timedelta

        from core.reports import health

        c = self.check({ping.REPORT_ENV: URL, ping.BOT_ENV: URL},
                       [(ping.REPORT_ENV, self.now - timedelta(hours=2), True),
                        (ping.BOT_ENV, self.now - timedelta(minutes=3), True)])
        self.assertEqual(c.state, health.OK, c.text)
        self.assertNotIn("1234abcd", c.text)

    def test_failed_or_old_bot_ping_is_a_warning(self):
        from datetime import timedelta

        from core.reports import health

        c = self.check({ping.REPORT_ENV: URL, ping.BOT_ENV: URL},
                       [(ping.BOT_ENV, self.now - timedelta(minutes=3), False)])
        self.assertEqual(c.state, health.WARN)
        self.assertIn("ulaşmadı", c.text)
        old = self.check({ping.REPORT_ENV: URL, ping.BOT_ENV: URL},
                         [(ping.BOT_ENV, self.now - timedelta(hours=2), True)])
        self.assertEqual(old.state, health.WARN)

    def test_one_address_missing_is_a_warning(self):
        from core.reports import health

        c = self.check({ping.REPORT_ENV: "", ping.BOT_ENV: URL})
        self.assertEqual(c.state, health.WARN)
        self.assertIn("HC_REPORT_URL", c.text)

    def test_information_does_not_change_the_verdict_or_alert(self):
        from core.reports import health

        checks = [health.Check("A", health.OK, "x"), health.Check("Dışarıdan izleme", health.INFO, "kurulmadı")]
        self.assertEqual(health.verdict(checks), f"{health.OK} SAĞLIKLI: tüm kontroller geçti")
        from bot import scheduler

        self.assertEqual(scheduler.due_alerts(checks, self.now, self.state.with_name("alerts.json")), [])


class AlarmDrillTest(unittest.TestCase):
    """MATURITY S2: a deliberate alarm proves the alert reaches the user; then the check is put back."""

    def run_drill(self, env, argv):
        import contextlib
        import io

        calls, out = [], io.StringIO()
        get = mock.Mock(side_effect=lambda url, timeout=None: calls.append(url) or SimpleNamespace(status_code=200))
        with mock.patch.dict("os.environ", env), mock.patch.object(ping, "_http_get", get), \
                contextlib.redirect_stdout(out):
            code = ping.main(argv)
        return code, calls, out.getvalue()

    def test_drill_sends_a_fail_and_says_what_to_expect(self):
        code, calls, text = self.run_drill({ping.REPORT_ENV: URL, ping.BOT_ENV: URL}, ["--drill"])
        self.assertEqual(code, 0)
        self.assertEqual(calls, [URL + "/fail"])
        self.assertIn("QuantBIST rapor", text)
        self.assertIn("--recover", text)
        self.assertNotIn("1234abcd", text)  # the address is never printed

    def test_recover_sends_success(self):
        code, calls, _ = self.run_drill({ping.REPORT_ENV: URL, ping.BOT_ENV: URL}, ["--recover"])
        self.assertEqual((code, calls), (0, [URL]))

    def test_without_addresses_nothing_is_sent(self):
        code, calls, text = self.run_drill({ping.REPORT_ENV: "", ping.BOT_ENV: ""}, ["--drill"])
        self.assertEqual((code, calls), (1, []))
        self.assertIn("OPERATIONS §7", text)


class RetryTest(unittest.TestCase):
    """Ö61: one network error used to lose the heartbeat (14.11: 18 failed pings in the evening, four in a
    row 22:04–22:19, at the 20-minute grace limit). One short retry; a 4xx (wrong address) is not retried."""

    def test_a_network_error_is_retried_once(self):
        get = mock.Mock(side_effect=[OSError("ağ yok"), SimpleNamespace(status_code=200)])
        with mock.patch("time.sleep") as slept, self.assertLogs("core.infrastructure.ping", level=logging.WARNING):
            self.assertTrue(ping.ping(URL, get=get, name=ping.BOT_ENV))
        self.assertEqual(get.call_count, 2)
        slept.assert_called_once()
        self.assertTrue(ping.last_pings()[ping.BOT_ENV]["ok"])

    def test_a_server_error_is_retried_and_two_failures_stay_failed(self):
        get = mock.Mock(side_effect=[SimpleNamespace(status_code=503), OSError("ağ yok")])
        with mock.patch("time.sleep"), self.assertLogs("core.infrastructure.ping", level=logging.WARNING):
            self.assertFalse(ping.ping(URL, get=get))
        self.assertEqual(get.call_count, 2)

    def test_a_wrong_address_is_not_retried(self):
        get = mock.Mock(return_value=SimpleNamespace(status_code=400))
        with mock.patch("time.sleep") as slept:
            self.assertFalse(ping.ping(URL, get=get))
        self.assertEqual(get.call_count, 1)
        slept.assert_not_called()


class FailureLayerTest(unittest.TestCase):
    """B-038 (audit 28.11.2026, CAN-5): 228 of 5030 pings failed, none between 01 and 07, 10-16 % between 18 and 23, and the
    log held only the exception's class, so a TLS failure, a name that did not resolve and a socket that did not answer
    looked alike, and the attempts that took 70-100 s did not show it. The line now also says the layer (TLS, DNS, TCP,
    other) and the seconds the attempt took. It reads CLASSES, never the exception's text: httpx puts the address there."""

    @staticmethod
    def chained(outer, inner):
        """`outer` raised from `inner`, the way httpx raises ConnectError from httpcore's, from the socket's own error."""

        try:
            try:
                raise inner
            except BaseException as caught:
                raise outer from caught
        except BaseException as raised:
            return raised

    def run_ping(self, attempts):
        """attempts: [(seconds the attempt took, the error it ended in)]; returns (what ping gave, the log text)."""

        clock = SimpleNamespace(now=1000.0)
        outcomes = iter(attempts)

        def get(url, timeout=None):
            seconds, error = next(outcomes)
            clock.now += seconds
            raise error

        with mock.patch("time.monotonic", side_effect=lambda: clock.now), mock.patch("time.sleep"), \
                self.assertLogs("core.infrastructure.ping", level=logging.WARNING) as logs:
            result = ping.ping(URL, get=get)
        return result, "\n".join(logs.output)

    def test_the_layer_is_read_from_the_classes_of_the_chain(self):
        cases = {
            "TLS": [ssl.SSLError(), ssl.SSLEOFError(), ssl.SSLCertVerificationError()],
            "DNS": [socket.gaierror(-2, "Name or service not known")],
            "TCP": [ConnectionRefusedError(), ConnectionResetError(), TimeoutError(), OSError(101, "unreachable")],
            "other": [ValueError("x"), RuntimeError("x")],
        }
        for layer, errors in cases.items():
            for error in errors:
                with self.subTest(layer=layer, error=type(error).__name__):
                    self.assertEqual(ping.failure_layer(error), layer)
                    # httpx wraps the socket's error twice: httpx.ConnectError <- httpcore.ConnectError <- the socket's
                    wrapped = self.chained(RuntimeError("outer"), self.chained(RuntimeError("middle"), error))
                    self.assertEqual(ping.failure_layer(wrapped), layer)

    def test_the_chain_real_httpx_raises(self):
        """Measured 04.12.2026 with httpx 0.28.1 on local sockets (a closed port, an unresolvable name, a server that answers
        the TLS hello with text or hangs up): ConnectError <- httpcore.ConnectError <- ConnectionRefusedError | gaierror |
        SSLError | SSLEOFError; a silent server: ReadTimeout <- httpcore.ReadTimeout <- TimeoutError."""

        import httpcore
        import httpx

        cases = [
            (httpx.ConnectError, httpcore.ConnectError, ConnectionRefusedError(), "TCP"),
            (httpx.ConnectError, httpcore.ConnectError, socket.gaierror(-2, "x"), "DNS"),
            (httpx.ConnectError, httpcore.ConnectError, ssl.SSLError(), "TLS"),
            (httpx.ConnectError, httpcore.ConnectError, ssl.SSLEOFError(), "TLS"),
            (httpx.ReadTimeout, httpcore.ReadTimeout, TimeoutError(), "TCP"),
            (httpx.ConnectTimeout, httpcore.ConnectTimeout, TimeoutError(), "TCP"),
        ]
        for outer, middle, root, layer in cases:
            with self.subTest(outer=outer.__name__, root=type(root).__name__):
                error = self.chained(outer("m"), self.chained(middle("m"), root))
                self.assertEqual(ping.failure_layer(error), layer)

    def test_an_error_raised_while_another_was_handled_counts_too(self):
        try:
            try:
                raise socket.gaierror(-2, "x")
            except OSError:
                raise RuntimeError("while handling")  # a __context__ only, no `from`
        except RuntimeError as error:
            self.assertEqual(ping.failure_layer(error), "DNS")

    def test_a_cause_set_by_hand_counts_and_wins_over_the_context(self):
        """`raise X from Y` outside an except block sets only __cause__; with both set Python itself shows the cause."""

        outer = RuntimeError("outer")
        outer.__cause__ = socket.gaierror(-2, "x")  # no __context__ at all
        self.assertEqual(ping.failure_layer(outer), "DNS")
        both = RuntimeError("both")
        both.__cause__ = ssl.SSLError()
        both.__context__ = socket.gaierror(-2, "x")
        self.assertEqual(ping.failure_layer(both), "TLS")

    def test_the_specific_layer_beats_the_generic_one(self):
        """SSLError and gaierror are OSErrors: asked as plain OSErrors they would all be TCP."""

        self.assertEqual(ping.failure_layer(self.chained(OSError("outer"), ssl.SSLError())), "TLS")
        self.assertEqual(ping.failure_layer(self.chained(OSError("outer"), socket.gaierror(-2, "x"))), "DNS")
        self.assertEqual(ping.failure_layer(self.chained(ssl.SSLError(), TimeoutError())), "TLS")
        self.assertEqual(ping.failure_layer(self.chained(socket.gaierror(-2, "x"), TimeoutError())), "DNS")
        self.assertEqual(ping.failure_layer(self.chained(OSError("outer"), TimeoutError())), "TCP")

    def test_a_chain_that_loops_ends(self):
        loop = RuntimeError("x")
        loop.__cause__ = loop
        self.assertEqual(ping.failure_layer(loop), "other")
        first, second = RuntimeError("a"), RuntimeError("b")
        first.__context__, second.__context__ = second, first
        self.assertEqual(ping.failure_layer(first), "other")
        ring = socket.gaierror(-2, "x")
        ring.__context__ = RuntimeError("y")
        ring.__context__.__context__ = ring  # a loop that still holds a DNS error
        self.assertEqual(ping.failure_layer(ring.__context__), "DNS")

    def test_the_log_line_names_the_class_the_layer_and_the_seconds(self):
        dns = self.chained(RuntimeError("connect failed " + URL), socket.gaierror(-3, "Temporary failure " + URL))
        result, text = self.run_ping([(71.6, dns), (0.4, ssl.SSLError("handshake " + URL))])
        self.assertFalse(result)
        self.assertIn("Monitoring ping failed (RuntimeError): layer DNS, 72 s", text)
        self.assertIn("Monitoring ping failed (SSLError): layer TLS, 0 s", text)

    def test_the_old_text_stays_the_beginning_of_the_line(self):
        _, text = self.run_ping([(0.0, OSError("x")), (0.0, OSError("x"))])
        self.assertIn("Monitoring ping failed (OSError)", text)  # docs/OPERATIONS.md and any search for the old line

    def test_neither_the_address_nor_the_text_of_the_error_is_logged(self):
        secret = "ÖZEL-METİN"
        error = self.chained(RuntimeError(secret + URL), socket.gaierror(-2, secret + URL))
        _, text = self.run_ping([(1.0, error), (1.0, error)])
        for piece in (secret, "1234abcd", "gizli", "hc-ping.com"):
            self.assertNotIn(piece, text)

    def test_a_diagnosis_that_fails_leaves_the_old_line_and_a_failed_ping(self):
        """Anything going wrong while the layer or the seconds are worked out: the line is the old one (the class alone) and
        ping still answers False; it never raises (docs: monitoring must never stop the report or the bot)."""

        get = mock.Mock(side_effect=OSError("x"))
        with mock.patch("time.sleep"), mock.patch.object(ping, "failure_layer", side_effect=RuntimeError("the diagnosis broke")), \
                self.assertLogs("core.infrastructure.ping", level=logging.WARNING) as logs:
            self.assertFalse(ping.ping(URL, get=get))
        text = "\n".join(logs.output)
        self.assertIn("Monitoring ping failed (OSError)", text)
        self.assertNotIn("layer", text)

    def test_the_other_outcomes_are_as_before(self):
        """A delivered ping and a server error (503) write nothing to the log; the retry still happens once."""

        get = mock.Mock(side_effect=[SimpleNamespace(status_code=503), SimpleNamespace(status_code=200)])
        with mock.patch("time.sleep") as slept, self.assertNoLogs("core.infrastructure.ping", level=logging.WARNING):
            self.assertTrue(ping.ping(URL, get=get))
        self.assertEqual((get.call_count, slept.call_count), (2, 1))
