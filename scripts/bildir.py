"""Send a short message to the QuantBIST Telegram chat (used by the PC updater).

    python bildir.py "mesaj metni"
    python bildir.py --file ozet.txt

Uses the project's own sender and .env (BOT_TOKEN, CHAT_ID); prints the
text too, so a failed send still leaves it in the task log.
"""

import sys
import traceback
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]  # Ö71: the folder this script is in, as in guncelle.py
sys.path.insert(0, str(PROJECT))

from core.infrastructure.outbox import scrub  # noqa: E402
from core.infrastructure.settings import require_bot_settings  # noqa: E402
from core.reports.daily import send_telegram  # noqa: E402


def main(argv: list[str]) -> int:
    from core.infrastructure.console import utf8_output

    utf8_output()  # S189 (4) audit 23.12: a redirected cp1254 stdout killed print(text) before the send
    if len(argv) == 2 and argv[0] == "--file":
        text = Path(argv[1]).read_text(encoding="utf-8")
    else:
        text = " ".join(argv)
    if not text.strip():
        print("bildir: boş mesaj", file=sys.stderr)
        return 2
    print(text)
    settings = require_bot_settings()
    try:
        # B-061, S139: recorded in logs/telegram_giden.jsonl as the updater's, not as the daily report (the default)
        send_telegram("🤖 Otomasyon\n" + text, settings.bot_token, settings.chat_id, source="güncelleyici")
    except Exception:  # noqa: BLE001 - B-003: the updater logs this output, so it never carries the token
        sys.stderr.write(scrub(traceback.format_exc()))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
