"""B-052 (denetim 28.11.2026): `scripts/bildir.main` never ran in any test.

bildir.py is the updater's only Telegram channel ("KURULDU", "KURULMADI", the install notices). If it breaks
silently the owner stops hearing about installs. tests/test_bildir.py only checks the script's folder. These tests
run `main(argv)` itself with a fake sender and fake settings:

1. text from the arguments, from `--file` (UTF-8), the "🤖 Otomasyon" prefix, token and chat id from the settings;
2. an empty message returns 2, prints the reason to stderr and sends nothing (the settings are not even read);
3. the text is printed first, so a failed send still leaves it in the updater's task log;
4. a failed send returns 1 and what reaches stderr never carries the bot token (B-003: the updater logs it).

No network: the sender and the settings are patched on the loaded module.
"""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bildir.py"
# Built at run time, as tests/test_repo_secrets.py asks: no token-shaped string may sit in a tracked file.
FAKE_TOKEN = "123456789" + ":" + "AA" + "FAKE" * 8
SETTINGS = SimpleNamespace(bot_token=FAKE_TOKEN, chat_id=4242)


def load():
    spec = importlib.util.spec_from_file_location("bildir_main_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(argv, send=None, settings=SETTINGS):
    module = load()
    sender = mock.Mock(side_effect=send) if send else mock.Mock()
    required = mock.Mock(return_value=settings)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(module, "send_telegram", sender), \
            mock.patch.object(module, "require_bot_settings", required), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(argv)
    return code, out.getvalue(), err.getvalue(), sender, required


class BildirMainTest(unittest.TestCase):
    def test_arguments_are_joined_and_sent_with_the_prefix_token_and_chat(self):
        code, out, err, sender, _ = run(["KURULDU:", "v0.99.166"])

        self.assertEqual(code, 0)
        sender.assert_called_once_with("🤖 Otomasyon\nKURULDU: v0.99.166", SETTINGS.bot_token, SETTINGS.chat_id,
                                       source="güncelleyici")  # B-061: logged as the updater's message
        self.assertEqual(err, "")

    def test_the_text_is_printed_so_a_failed_send_still_leaves_it_in_the_log(self):
        _, out, _, _, _ = run(["bir mesaj"])

        self.assertEqual(out.strip(), "bir mesaj")

    def test_file_text_is_read_as_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ozet.txt"
            path.write_text("Güncelleme tamam: şğıöüç ✅", encoding="utf-8")

            code, out, _, sender, _ = run(["--file", str(path)])

        self.assertEqual(code, 0)
        self.assertEqual(sender.call_args.args[0], "🤖 Otomasyon\nGüncelleme tamam: şğıöüç ✅")

    def test_an_empty_message_returns_2_and_sends_nothing(self):
        for argv in ([], ["", " "], ["   "]):
            with self.subTest(argv=argv):
                code, out, err, sender, required = run(argv)

                self.assertEqual(code, 2)
                self.assertIn("bildir: boş mesaj", err)
                sender.assert_not_called()
                required.assert_not_called()

    def test_an_empty_file_returns_2(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bos.txt"
            path.write_text("\n  \n", encoding="utf-8")

            code, _, err, sender, _ = run(["--file", str(path)])

        self.assertEqual((code, sender.called), (2, False))
        self.assertIn("boş mesaj", err)

    def test_a_failed_send_returns_1_and_the_token_never_reaches_stderr(self):
        url = f"https://api.telegram.org/bot{SETTINGS.bot_token}/sendMessage"
        boom = RuntimeError(f"Client error '400 Bad Request' for url '{url}'")

        code, out, err, _, _ = run(["KURULMADI"], send=boom)

        self.assertEqual(code, 1)
        self.assertIn("RuntimeError", err)  # the failure is still reported
        self.assertNotIn(SETTINGS.bot_token, err)
        self.assertNotIn(SETTINGS.bot_token.split(":")[1], err)
        self.assertIn("[gizli]", err)
        self.assertNotIn(SETTINGS.bot_token, out)  # the printed text is the message, not the exception


if __name__ == "__main__":
    unittest.main()
