"""B-050 (denetim 28.11.2026): the Telegram 429 branch of the report sender had no test.

`core/reports/daily._send_part` treats a 429 like a network error or a 5xx: it raises and retries after the fixed
pauses `SEND_PAUSES` (5 s, then 20 s). `SendRetryTest` in test_write_safety.py covers the network error, the 5xx,
the three attempts and the wrong token; the 429 itself was never exercised, so nothing would notice if it began to
count as a refusal (a 4xx: no retry, TelegramSendError) and a rate-limited message were lost.

Telegram's own wait (`parameters.retry_after` in the 429 body) is NOT read on this path (finding S-8); the bot's
own sender in bot/application.py does read it (RetryAfter). Test 4 pins that difference on purpose. Changing the
report sender to honour retry_after is a behaviour change for the owner to approve; it must update test 4.

No network, no real wait: `post` and `sleep` are injected, the sent record is patched.
"""

import unittest
from types import SimpleNamespace
from unittest import mock

from core.reports import daily


def response(status, retry_after=None):
    body = {"ok": False, "description": "Too Many Requests"}
    if retry_after is not None:
        body["parameters"] = {"retry_after": retry_after}
    return SimpleNamespace(status_code=status, raise_for_status=lambda: None, json=lambda: body)


def sender(outcomes):
    calls = []

    def post(url, json=None, timeout=None):
        calls.append(json["text"])
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return post, calls


class Telegram429Test(unittest.TestCase):
    def test_a_429_is_retried_and_the_second_attempt_goes_out(self):
        post, calls = sender([response(429), response(200)])
        pauses = []

        with mock.patch("core.infrastructure.outbox.record") as record:
            daily.send_telegram("rapor", "T", 1, post=post, sleep=pauses.append)

        self.assertEqual(len(calls), 2)
        self.assertEqual(pauses, [daily.SEND_PAUSES[0]])
        record.assert_called_once_with("günlük rapor", "rapor", True)

    def test_a_429_is_not_a_refusal(self):
        """A 4xx refusal (wrong token, bad chat) is never retried and raises TelegramSendError; a 429 must not."""

        post, calls = sender([response(429)] * daily.SEND_ATTEMPTS)

        with mock.patch("core.infrastructure.outbox.record"):
            with self.assertRaises(ConnectionError) as caught:
                daily.send_telegram("rapor", "T", 1, post=post, sleep=lambda s: None)

        self.assertNotIsInstance(caught.exception, daily.TelegramSendError)
        self.assertIn("429", str(caught.exception))
        self.assertEqual(len(calls), daily.SEND_ATTEMPTS)

    def test_three_429s_give_up_and_the_failed_part_is_recorded(self):
        post, calls = sender([response(429)] * daily.SEND_ATTEMPTS)
        pauses = []

        with mock.patch("core.infrastructure.outbox.record") as record:
            with self.assertRaises(ConnectionError):
                daily.send_telegram("rapor", "T", 1, post=post, sleep=pauses.append)

        self.assertEqual(pauses, list(daily.SEND_PAUSES))  # waits between the attempts, none after the last
        record.assert_called_once_with("günlük rapor", "rapor", False)  # a lost message is visible (B-001/B-002)

    def test_current_behaviour_telegrams_retry_after_is_not_used(self):
        """Pins finding S-8 as it is today: the wait comes from SEND_PAUSES, not from the 429 body."""

        post, _ = sender([response(429, retry_after=90), response(200)])
        pauses = []

        with mock.patch("core.infrastructure.outbox.record"):
            daily.send_telegram("rapor", "T", 1, post=post, sleep=pauses.append)

        self.assertEqual(pauses, [daily.SEND_PAUSES[0]])
        self.assertNotIn(90, pauses)

    def test_a_429_in_the_middle_of_a_long_report_retries_only_that_part(self):
        parts = ["bir " * 1500, "iki " * 1500]
        post, calls = sender([response(200), response(429), response(200)])

        with mock.patch("core.infrastructure.outbox.record") as record, \
                mock.patch.object(daily, "split_text", return_value=parts):
            daily.send_telegram("uzun rapor", "T", 1, post=post, sleep=lambda s: None)

        self.assertEqual(calls, [parts[0], parts[1], parts[1]])  # a part that went out is never sent twice
        self.assertEqual([c.args[2] for c in record.call_args_list], [True, True])


if __name__ == "__main__":
    unittest.main()
