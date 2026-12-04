"""
QuantBIST
Outside monitoring: a ping to Healthchecks.io (docs/OPERATIONS.md, "Dışarıdan izleme").

The outside service raises the alarm when a ping does not arrive in time, which also covers a
switched-off computer. Two addresses in .env, both secret (anyone with them can ping):

    HC_REPORT_URL   pinged after every scheduled daily report (/fail when it did not go out)
    HC_BOT_URL      pinged with the bot's 5-minute heartbeat

Without an address nothing is sent. A network error or 5xx is retried once (Ö61). A ping never raises, and the address is never logged.
A failed attempt is logged as its exception's class, the layer it died in (B-038: TLS, DNS, TCP or other) and the seconds it
took, never the exception's text. With `name`, the outcome (time, delivered, /fail or not; never the address) is kept in
logs/monitoring.json for /durum.
"""

from __future__ import annotations

import json
import os
import socket
import ssl
import time

from core.config.paths import LOG_DIR
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)

REPORT_ENV = "HC_REPORT_URL"
BOT_ENV = "HC_BOT_URL"
TIMEOUT = 10
RETRY_WAIT = 30  # Ö61: one network error or 5xx is retried once after this many seconds (a 4xx is not)
STATE_FILE = LOG_DIR / "monitoring.json"
_http_get = None  # tests replace it: a test run must never reach the real monitoring service


def address(name: str) -> str:
    import core.infrastructure.settings  # noqa: F401 - loads .env into the environment

    # a URL has no spaces: one copied in by mistake (PC 27.10, after ".com/") is dropped
    return "".join(os.getenv(name, "").split())


def address_problem(name: str) -> str | None:
    """What is wrong with the address's shape, in words that never contain the address; None when fine."""

    value = address(name)
    if not value:
        return None
    if "<" in value or ">" in value:
        return "örnek metin kalmış (< >); Healthchecks'teki gerçek adresi yapıştırın"
    if not value.startswith("https://"):
        return "https:// ile başlamıyor"
    if not value.removeprefix("https://").partition("/")[2].strip("/"):
        return "kod yok (adres / ile bitiyor)"
    return None


_LAYERS = (("TLS", ssl.SSLError), ("DNS", socket.gaierror), ("TCP", OSError))  # the first two are OSErrors too: ask them first


def failure_layer(exc: BaseException) -> str:
    """B-038: the layer a failed ping died in. "TLS": ssl.SSLError (handshake, certificate, a peer that hung up in it);
    "DNS": socket.gaierror (the name did not resolve); "TCP": any other socket error (refused, reset, unreachable, timed
    out); "other": no socket error in the chain (the HTTP library's own). Read from the CLASSES along the chain (`raise ...
    from`, or an error raised while another was handled), never from a message: httpx puts the address in its messages."""

    chain, seen = [], set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        chain.append(exc)
        exc = exc.__cause__ if exc.__cause__ is not None else exc.__context__
    for layer, kind in _LAYERS:
        if any(isinstance(item, kind) for item in chain):
            return layer
    return "other"


def _failure_note(exc: BaseException, started: float) -> str:
    """B-038: ": layer DNS, 72 s", what the log line says after the class. A diagnosis that fails leaves the old line (the class
    alone): it must never turn a failed ping into a raised one."""

    try:
        return f": layer {failure_layer(exc)}, {round(time.monotonic() - started)} s"
    except Exception:  # noqa: BLE001 - monitoring must never stop the report or the bot
        return ""


def ping(url: str, fail: bool = False, get=None, name: str | None = None, state_path=None, now=None) -> bool:
    """GET url (or url/fail). True when the service answered; never raises."""

    if not url:
        return False

    get = get or _http_get or __import__("httpx").get
    for attempt in range(2):
        if attempt:
            time.sleep(RETRY_WAIT)
        started = time.monotonic()
        try:
            code = int(getattr(get(url.rstrip("/") + ("/fail" if fail else ""), timeout=TIMEOUT), "status_code", 200))
        except Exception as exc:  # noqa: BLE001 - monitoring must never stop the report or the bot
            logger.warning("Monitoring ping failed (%s)%s", type(exc).__name__, _failure_note(exc, started))
            code = None
        ok = code is not None and code < 400
        if ok or (code is not None and code < 500):  # delivered, or a wrong address a retry cannot fix
            break
    if name:
        _record(name, ok, fail, state_path, now)
    return ok


def last_pings(state_path=None) -> dict:
    """{env name: {"at": iso time, "ok": delivered, "fail": sent as /fail}}; {} when unknown."""

    from pathlib import Path

    try:
        return json.loads(Path(state_path or STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _record(name: str, ok: bool, fail: bool, state_path=None, now=None) -> None:
    from pathlib import Path

    from core.market.calendar import now_istanbul

    path = Path(state_path or STATE_FILE)
    try:
        state = last_pings(path)
        state[name] = {"at": (now or now_istanbul()).isoformat(timespec="seconds"), "ok": ok, "fail": fail}
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")  # the bot and the report task may write at once
        tmp.write_text(json.dumps(state, indent=1), encoding="utf-8")
        tmp.replace(path)
    except OSError as exc:  # recording is for /durum only; never stops anything
        logger.warning("Monitoring state not saved (%s)", type(exc).__name__)


def main(argv: list[str] | None = None) -> int:
    """Alarm drill (MATURITY S2): --drill marks "QuantBIST rapor" as failed so the alert must reach you;
    --recover puts it back. The address is never printed."""

    import argparse

    from core.infrastructure.console import utf8_output

    utf8_output()
    parser = argparse.ArgumentParser(description="Healthchecks alarm drill")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--drill", action="store_true", help="send /fail to the report check (a real alarm)")
    group.add_argument("--recover", action="store_true", help="send success to the report check")
    args = parser.parse_args(argv)

    url = address(REPORT_ENV)
    if address_problem(REPORT_ENV):
        print(f"HC_REPORT_URL biçimi hatalı: {address_problem(REPORT_ENV)}. Hiçbir şey gönderilmedi.")
        return 1
    if not url:
        print("HC_REPORT_URL .env'de yok: önce izlemeyi kurun (OPERATIONS §7). Hiçbir şey gönderilmedi.")
        return 1
    if not ping(url, fail=args.drill, name=REPORT_ENV):
        print("Servise ulaşılamadı; internet bağlantısını kontrol edip tekrar deneyin.")
        return 1
    if args.drill:
        print('Gönderildi: "QuantBIST rapor" kontrolü şimdi DOWN. 1-2 dakika içinde Telegram/e-posta alarmı gelmeli.\n'
              "Alarm geldiyse tatbikat başarılı. Kontrolü geri almak için: python -m core.infrastructure.ping --recover")
    else:
        print('Gönderildi: "QuantBIST rapor" kontrolü yeniden UP; "geri geldi" bildirimi de gelmeli.')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["BOT_ENV", "REPORT_ENV", "STATE_FILE", "address", "address_problem", "last_pings", "main", "ping"]
