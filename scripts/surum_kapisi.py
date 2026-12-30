"""
QuantBIST
Release gate (10.11.2026, the user's delegation; docs/OPERATIONS.md §5a, skill `surum-kapisi`).

    python scripts/surum_kapisi.py SHA [--testler-gecti] [--birlestir | --onay-yaz [--sahip-karari N]] [--slo-kaydet]

Checks every condition and prints ✅/❌ per line. With --birlestir and every condition passed, the bot branch
is fast-forwarded to SHA (never a force push). Nothing is ever written into the live folder: the live folder
is only read (git, logs). Run from a worktree, never from the live folder.

The updater installs only a commit that has this gate's record (S140; scripts/kurulum_kurali.py,
cikti/kapi_onay.jsonl). --birlestir writes it before the push and cancels it when the push fails. --onay-yaz writes
it without pushing, for what is pushed by hand: an ALONE package (row 7 then asks a green dr-drill of the same SHA,
and the weekend for the updater, backup and setup files), or a commit that is on the bot branch without a record.
--sahip-karari N (only with --onay-yaz): the owner's exception written in KARARLAR N, for an emergency revert
(as KARARLAR 33): rows 2, 3, 5 and the automatic brake of row 0 may be closed, no other row.

Conditions (all required):
1. tests and ruff passed locally on SHA (declared with --testler-gecti) and the CI run of SHA is green;
2. the live version is healthy: its SHA and version, a "Telegram bot started" line and >= 3 heartbeats without
   an ERROR of the bot since that start (B-040: an ERROR of the yfinance logger is counted, it does not close
   the row; a data problem is caught by row 3's data freshness SLO);
3. no SLO is worse than at the previous install (cikti/slo_son.json);
4. the install (the updater's next :40 run after CI) is outside 09:40-18:15 and 18:00-20:00 on a session day
   (weekends and holidays are open all day; the updater runs 07:40-23:40) and never at 23:40 (S207); it is
   checked for a fast, a usual and a slow CI run (CI_RANGE);
5. one package at a time (the bot branch equals the live SHA, or has the live version: K-95) and at most 4
   installs a day;
8. the PC is on mains power; on battery the merge waits (18.11.2026, D.1b: on battery the updater's speed test
   failed the 17.11 20:40 and 21:40 installs). Every run appends its power state to cikti/kapi_guc.csv.
Also: no stop flag, no local change in the live folder, the chain is a fast-forward, and a change to the
updater, backup, restore or personal record format never goes in a package (asked, installed alone).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))  # this folder: loaded by path in the tests
import kurulum_kurali as kural  # noqa: E402
from kurulum_kurali import UPDATER_FIRST, UPDATER_LAST, window_ok  # noqa: E402

LIVE = Path(r"C:\Projeler\QuantBIST-yeni")
TOOLS = Path(r"C:\Projeler\QuantBIST-araclar")
OUT = TOOLS / "cikti"
BRANCH = "claude/borsa-bot-creation-n7nmc9"
REPO = "hsnklc044-jpg/bist-ai-telegram-bot"
STOP_FLAGS = (LIVE / "data" / "otonom_dur.flag", OUT / "otonom_dur.flag")
LOCK = OUT / "birlestirme.lock"
MAX_INSTALLS = 4
CI_MINUTES = 25
CI_RANGE = (13, CI_MINUTES, 50)  # S207: the bot branch's CI took 22-36 minutes (24.12-29.12.2026), 14 on 15.12
ALONE = ("scripts/guncelle.py", "scripts/register_update_task.ps1", "core/backup.py", "core/infrastructure/csvfiles.py",
         "core/signals/store.py", "scripts/setup.ps1", "requirements.lock",  # Ö55: was "setup.ps1"
         "scripts/kurulum_kurali.py")  # S140: the updater's own rules
WEEKEND = ("scripts/guncelle.py", "scripts/kurulum_kurali.py", "scripts/register_update_task.ps1", "core/backup.py",
           "scripts/setup.ps1")  # KARARLAR 19 (1): the updater, backup and setup only at the weekend
DRILL = "Disaster recovery drill (Windows)"  # the workflow's name in .github/workflows/dr-drill.yml
AUTO_BRAKE = "0 fren"  # row 0 closed only by the automatic brake (cikti/), not by the owner's /otonom_dur
EXCEPTED = (AUTO_BRAKE, "2", "3", "5")  # the rows an owner's decision may leave out (KARARLAR 33)
RANK = {"✅": 0, "❔": 1, "⚠️": 2, "🛑": 3}
EXTERNAL_LOGGERS = ("yfinance",)  # B-040: their ERROR lines are counted in row 2, they do not close it
# S195 (owner 18.12.2026, G option 1): this one ERROR line is not counted in row 2, only while the live SHA is
# the one it happened on; the first install changes the live SHA and the exception has no effect after it.
# 22.12.2026 (owner in the coordinator session: "İstisna veriyorum"): the DNS outage line of 18:33:42 (__main__
# "Screen subscriptions failed", getaddrinfo 11002) on live 7bdbee1, bound the same way and to its message text
# (None: S195 keeps its original binding without the message).
ONE_TIME_EXCEPTIONS = (
    ("2026-12-17 15:35:36", "bot.handlers", "4da1da773fee76f1c489f9755c7214525d2b7cff", None,
     "S195, sahip 18.12"),
    ("2026-12-22 18:33:42", "__main__", "7bdbee152b4b8be0691e3d6e2714150631d15745",
     "Screen subscriptions failed", "sahip 22.12"),
)


# --- pure rules (tested) --------------------------------------------------------------------------

def next_install(merged: datetime, ci_minutes: int = CI_MINUTES) -> datetime:
    """The updater's first run after CI is green: hourly at :40 from 07:40 to 23:40; 18:00-20:00 it waits for
    the daily report, so a run in that window installs nothing."""

    t = (merged + timedelta(minutes=ci_minutes)).replace(second=0, microsecond=0)
    t = t.replace(minute=40) if t.minute <= 40 else (t + timedelta(hours=1)).replace(minute=40)
    while True:
        if t.hour < UPDATER_FIRST:
            t = t.replace(hour=UPDATER_FIRST, minute=40)
        elif t.hour > UPDATER_LAST:
            t = (t + timedelta(days=1)).replace(hour=UPDATER_FIRST, minute=40)
        elif kural.report_window(t):
            t = t.replace(hour=20, minute=40)
        else:
            return t


def merge_window(merged: datetime, session_day) -> tuple[bool, str]:
    """window_ok for each CI time of CI_RANGE: a merge is refused if any of them would install in a closed slot.
    session_day: a function of the date."""

    for minutes in (CI_MINUTES, *CI_RANGE):  # the usual CI first: its text is the row's text when all pass
        at = next_install(merged, minutes)
        ok, detail = window_ok(at, session_day(at.date()))
        if not ok:
            return False, f"CI {minutes} dk sürerse {detail}"
    at = next_install(merged)
    return True, window_ok(at, session_day(at.date()))[1]


def read_bot_log(log_dir: Path) -> list[str]:
    """Bot log lines, rotated files first (oldest to newest): the start line may be in quantbist.log.N."""

    rotated = sorted(log_dir.glob("quantbist.log.*"), key=lambda p: int(p.suffix[1:]), reverse=True)
    return [line for path in (*rotated, log_dir / "quantbist.log")
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]


def installs_on(log_lines: list[str], day: date) -> list[str]:
    """Versions installed on `day`: a "Telegram bot started" line whose version differs from the one before."""

    found, previous = [], None
    for line in log_lines:
        m = re.search(r"QuantBIST v([\d.]+) Telegram bot started", line)
        if not m:
            continue
        if line[:10] == day.isoformat() and previous is not None and m.group(1) != previous:
            found.append(m.group(1))
        previous = m.group(1)
    return found


def slo_worse(previous: dict, current: dict, tolerance: float = 0.005) -> list[str]:
    """SLOs whose state is worse, or whose value fell by more than `tolerance`, than at the previous install."""

    worse = []
    for name, (state, value) in current.items():
        if name not in previous:
            continue
        p_state, p_value = previous[name]
        if RANK.get(state, 9) > RANK.get(p_state, 9):
            worse.append(f"{name}: {p_state} → {state}")
        elif value is not None and p_value is not None and value < p_value - tolerance:
            worse.append(f"{name}: {p_value:.3f} → {value:.3f}")
    return worse


def external_error(line: str) -> bool:
    """Audit B-040 (KARARLAR 16 (1)): the logger name field of the line (core/infrastructure/logger.py LOG_FORMAT
    "asctime | levelname | name | message") is an external library's: yfinance or a child of it. The message
    text never decides, so the bot's own logger writing about yfinance still counts as the bot's ERROR."""

    parts = line.split(" | ", 3)
    name = parts[2].strip() if len(parts) == 4 else ""
    return any(name == lib or name.startswith(lib + ".") for lib in EXTERNAL_LOGGERS)


def one_time_exception(line: str, live_sha: str | None) -> bool:
    """S195 and 22.12: the exact line (time to the second, ERROR, logger, message where given) on the live SHA it happened on."""

    return _exception_label(line, live_sha) is not None


def _exception_label(line: str, live_sha: str | None) -> str | None:
    parts = line.split(" | ", 3)
    if len(parts) != 4 or parts[1].strip() != "ERROR":
        return None
    for when, logger, sha, message, label in ONE_TIME_EXCEPTIONS:
        if (live_sha == sha and parts[0][:19] == when and parts[2].strip() == logger
                and (message is None or parts[3].strip() == message)):
            return f"{label}: {when} {logger}"
    return None


def live_health(log_lines: list[str], beats: list[datetime], version: str,
                live_sha: str | None = None) -> tuple[bool, str]:
    starts = [ln for ln in log_lines if f"QuantBIST v{version} Telegram bot started" in ln]
    if not starts:
        return False, f"v{version} için 'Telegram bot started' satırı yok"
    started = datetime.fromisoformat(starts[-1][:19])
    since = [ln for ln in log_lines if ln[:19] >= started.isoformat(sep=" ") and "| ERROR |" in ln]
    excepted = [ln for ln in since if one_time_exception(ln, live_sha)]
    since = [ln for ln in since if ln not in excepted]
    external = [ln for ln in since if external_error(ln)]
    errors = [ln for ln in since if not external_error(ln)]
    after = [b for b in beats if b.replace(tzinfo=None) >= started]
    ok = len(after) >= 3 and not errors
    return ok, (f"v{version} başlangıç {started:%d.%m %H:%M}; sonrasında {len(after)} yaşam sinyali, {len(errors)} ERROR"
                + (f" (ilk: {errors[0][:100]})" if errors else "")
                + (f"; dış kaynak ERROR {len(external)} (yfinance, satır 2'yi kapatmaz; veri tazeliği satır 3'te)"
                   if external else "")
                + (f"; tek seferlik istisna {len(excepted)} ({_exception_label(excepted[0], live_sha)})"
                   if excepted else ""))


def nothing_pending(tip: str, head: str, tip_version: str | None, live_version: str) -> bool:
    """Row 5: no package is waiting for the updater. The updater installs only a higher pyproject version, so a
    bot-branch tip that keeps the live version (a docs/tests merge) is never installed and is not pending."""
    return tip == head or (tip_version is not None and tip_version == live_version)


def power_state(ac_line_status: int | None) -> str:
    """Windows SYSTEM_POWER_STATUS.ACLineStatus: 1 mains, 0 battery, 255 or missing unknown."""
    return {1: "şebeke", 0: "pil"}.get(ac_line_status, "bilinmiyor")


def power_ok(state: str) -> bool:
    """Row 8: only on mains power; unknown counts as not mains."""
    return state == "şebeke"


def record_power(path: Path, at: str, sha: str, state: str) -> None:
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write("zaman,sha,guc\n")
        f.write(f"{at},{sha},{state}\n")


def alone_files(changed: list[str]) -> list[str]:
    return [f for f in changed if f in ALONE]


# --- the live facts (read only) -------------------------------------------------------------------

def _git(*args, cwd=LIVE) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def resolve_full_sha(sha: str, cwd=None) -> str | None:
    """Short SHA -> full SHA (GitHub's head_sha filter matches only the full one; finding 8, 19.11.2026)."""
    out = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"],
                         cwd=cwd or Path.cwd(), capture_output=True, text=True, encoding="utf-8").stdout.strip()
    return out if re.fullmatch(r"[0-9a-f]{40}", out) else None


def _get_json(url: str) -> dict:
    return json.load(urllib.request.urlopen(url, timeout=15))


def _branches_of(sha: str) -> list[str]:
    """Remote branches that contain the SHA (for the branch-query fallback; repair queue 3, 24.11.2026)."""
    out = _git("branch", "-r", "--contains", sha, "--format=%(refname:short)")
    return [b.removeprefix("origin/") for b in out.splitlines() if b.startswith("origin/") and "HEAD" not in b][:3]


def _ci_runs(sha: str, workflow: str = "CI") -> list[dict]:
    """CI (or another workflow's) runs of the SHA. If the head_sha query is empty, retry by branch and match the SHA ourselves."""
    base = f"https://api.github.com/repos/{REPO}/actions/runs"
    runs = [r for r in _get_json(f"{base}?head_sha={sha}").get("workflow_runs", []) if r.get("name") == workflow]
    if runs:
        return runs
    for branch in _branches_of(sha):
        found = [r for r in _get_json(f"{base}?branch={branch}&per_page=50").get("workflow_runs", [])
                 if r.get("name") == workflow and r.get("head_sha") == sha]
        if found:
            return found
    return []


def _ci(sha: str, workflow: str = "CI") -> tuple[bool, str]:
    try:
        runs = _ci_runs(sha, workflow)
    except Exception as exc:  # noqa: BLE001
        return False, f"CI sorgulanamadı ({type(exc).__name__})"
    if not runs:
        return False, "CI çalışması yok"
    ok = all(r["status"] == "completed" and r["conclusion"] == "success" for r in runs)
    return ok, ", ".join(f"{r['status']}/{r['conclusion']} {r['html_url']}" for r in runs)


def _drill(sha: str) -> tuple[bool, str]:
    return _ci(sha, DRILL)


def approval_record() -> Path:
    return kural.approval_record(OUT)


def owner_decision(number: str, sha: str) -> bool:
    """KARARLAR (cikti/koordinator/KARARLAR.md) has a row of this number, "| 33 | ..." or its later addition
    "| 33 ek | ...", that holds the exact text "istisna: <first 7 characters of the commit>": a decision about
    something else, an exception for another commit or a refusal ("istisna yoktur") opens nothing."""

    try:
        text = (OUT / "koordinator" / "KARARLAR.md").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return False
    return number.isdigit() and any(re.match(rf"\| {number}( ek( \d+)?)? \|", line) and f"istisna: {sha[:7]}" in line
                                    for line in text.splitlines())


def alone_ok(alone: list[str], sha: str, at: datetime, changed: list[str] = ()) -> tuple[bool, str]:
    """--onay-yaz: an ALONE package's own conditions (skill surum-kapisi, "Paket dışı")."""

    drilled, text = _drill(sha)
    late = [f for f in alone if f in WEEKEND and at.weekday() < 5]
    other = [f for f in changed if f not in alone and not f.startswith(("tests/", "docs/"))]  # for the reader only
    return drilled and not late, (f"{alone} tek başına; dr-drill {text}"
                                  + (f"; pakette başka kod da var: {other}" if other else "")
                                  + (f"; {late} yalnız hafta sonu kurulur" if late else ""))


def _ac_line_status() -> int | None:
    try:
        import ctypes

        class _Status(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]

        status = _Status()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return None
        return status.ACLineStatus
    except (AttributeError, OSError):
        return None


def _slo_now() -> dict:
    sys.path.insert(0, str(LIVE))
    import logging

    logging.disable(logging.CRITICAL)
    from core.market.calendar import now_istanbul
    from core.reports import slo

    return {r.name: (r.state, r.value) for r in slo.measure(now_istanbul())}


def write_record(sha: str, closed: list[str], decision: str | None) -> int:
    """--onay-yaz: the record without a push. Every row must be open; with the owner's decision only the rows of
    EXCEPTED may be closed, and the record names them."""

    note = ""
    if closed:
        if decision is None:
            return 1
        if not owner_decision(decision, sha):
            print(f"❌ KARARLAR {decision} satırında 'istisna: {sha[:7]}' yazısı bulunamadı; onay kaydı yazılmadı")
            return 1
        if not set(closed) <= set(EXCEPTED):
            print(f"❌ sahip kararı bu satırları kapsamaz: {[c for c in closed if c not in EXCEPTED]}; kayıt yazılmadı")
            return 1
        note = f"KARARLAR {decision}; aranmayan satırlar: {', '.join(closed)}"
    try:
        kural.write_approval(approval_record(), sha, kural.APPROVED, "onay-yaz", note)
    except OSError as exc:
        print(f"❌ onay kaydı yazılamadı: {exc}")
        return 1
    print(f"ONAY YAZILDI {sha}{f' ({note})' if note else ''}; bot dalına gönderilmedi, elle ileri sarılır")
    return 0


def cancel_record(sha: str) -> None:
    try:
        kural.write_approval(approval_record(), sha, kural.CANCELLED, "birlestir", "git push başarısız")
    except OSError as exc:
        print(f"⚠️ onay kaydı geri alınamadı: {exc}")


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sha = argv[0]
    record, decision = "--onay-yaz" in argv, None
    if "--sahip-karari" in argv:
        decision = next(iter(argv[argv.index("--sahip-karari") + 1:]), None)
        if not record or decision is None:
            print("❌ --sahip-karari N yalnız --onay-yaz ile kullanılır")
            return 2
    if record and "--birlestir" in argv:
        print("❌ --onay-yaz ile --birlestir birlikte kullanılmaz; --birlestir onayı kendisi yazar")
        return 2
    full = resolve_full_sha(sha)
    if full is None:
        print(f"❌ SHA çözümlenemedi: {sha}")
        return 2
    sha = full
    tests_ok, merge, save = "--testler-gecti" in argv, "--birlestir" in argv, "--slo-kaydet" in argv
    here = Path.cwd().resolve()
    if here == LIVE.resolve() or LIVE.resolve() in here.parents:
        print("❌ canlı klasörden çalıştırılamaz; bir worktree'den çalıştır")
        return 2
    closed = []

    def check(name, ok, detail, key=None):
        if not ok:
            closed.append(key or name[0])
        print(f"{'✅' if ok else '❌'} {name}: {detail}")

    flags = [str(f) for f in STOP_FLAGS if f.exists()]
    check("0 durdurma bayrağı yok", not flags, flags or "yok",
          AUTO_BRAKE if flags == [str(OUT / "otonom_dur.flag")] else None)
    dirty = _git("status", "--porcelain", "--untracked-files=no")
    check("0 canlı klasörde yerel değişiklik yok", not dirty, dirty[:200] or "temiz")

    ci_ok, ci_text = _ci(sha)
    check("1 tam test + ruff yerelde, CI yeşil", tests_ok and ci_ok,
          f"yerel {'geçti (beyan)' if tests_ok else 'BEYAN YOK'}; CI {ci_text}")

    subprocess.run(["git", "fetch", "-q", "origin", BRANCH], cwd=here)
    head = _git("rev-parse", "HEAD")
    version = re.search(r'^version = "([^"]+)"', _git("show", "HEAD:pyproject.toml"), re.M).group(1)
    log = read_bot_log(LIVE / "logs")
    beats = [datetime.fromisoformat(r.split(",")[0])
             for r in (LIVE / "logs" / "heartbeats.csv").read_text(encoding="utf-8").splitlines()[1:] if r]
    ok, detail = live_health(log, beats, version, head)
    check("2 canlı sürüm sağlıklı", ok, f"canlı {head[:7]} {detail}")

    current = _slo_now()
    prev_file = OUT / "slo_son.json"
    previous = json.loads(prev_file.read_text(encoding="utf-8")) if prev_file.exists() else {}
    worse = slo_worse(previous, current)
    check("3 hiçbir SLO kötüleşmedi", bool(previous) and not worse,
          "önceki kayıt yok" if not previous else (worse or "aynı ya da daha iyi"))
    critical = [n for n, (s, _) in current.items() if s == "🛑"]
    if critical:
        print(f"🛑 FREN: KRİTİK SLO {critical}")

    sys.path.insert(0, str(LIVE))
    from core.market.calendar import is_session_day

    now = datetime.now()
    at = next_install(now)
    ok, detail = merge_window(now, is_session_day)
    check("4 kurulum zamanı", ok, detail)

    tip = _git("rev-parse", f"origin/{BRANCH}", cwd=here)
    today = installs_on(log, at.date())
    tip_toml = _git("show", f"origin/{BRANCH}:pyproject.toml", cwd=here)
    tip_match = re.search(r'^version = "([^"]+)"', tip_toml, re.M)
    tip_version = tip_match.group(1) if tip_match else None
    waiting = record and tip == sha  # already pushed without a record: this package itself waits, compare with the live
    check("5 tek paket, günde ≤4 kurulum",
          (waiting or nothing_pending(tip, head, tip_version, version)) and len(today) < MAX_INSTALLS,
          f"bot dalı {tip[:7]} v{tip_version} / canlı {head[:7]} v{version}; "
          f"{at:%d.%m} günü kurulan {len(today)} {today}")

    base = head if waiting else tip
    ff = subprocess.run(["git", "merge-base", "--is-ancestor", base, sha], cwd=here).returncode == 0
    check("6 zincir ileri sarılabilir", ff, f"{base[:7]} → {sha[:7]}")
    changed = _git("diff", "--name-only", base, sha, cwd=here).splitlines()
    alone = alone_files(changed)
    ok, detail = alone_ok(alone, sha, at, changed) if alone and record else (not alone, alone or "yok")
    check("7 paket istisnası yok (güncelleyici/yedek/geri yükleme/kayıt biçimi)", ok, detail)

    power = power_state(_ac_line_status())
    record_power(OUT / "kapi_guc.csv", f"{datetime.now():%Y-%m-%d %H:%M}", sha[:7], power)
    check("8 şebeke gücü (pildeyse kurulum ertelenir)", power_ok(power), f"{power}; kayıt {OUT / 'kapi_guc.csv'}")

    if save:
        prev_file.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")
        print(f"SLO kaydı: {prev_file}")
    passed = not closed
    print("KAPI:", "AÇIK" if passed else "KAPALI")
    if record:
        return write_record(sha, closed, decision)
    if not (passed and merge):
        return 0 if passed else 1
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print(f"❌ başka bir oturum birleştiriyor: {LOCK}")
        return 1
    try:
        os.write(fd, f"{datetime.now():%Y-%m-%d %H:%M} {sha}\n".encode())
        try:  # S140: before the push, so a commit on the bot branch never waits for its record
            kural.write_approval(approval_record(), sha, kural.APPROVED, "birlestir")
        except OSError as exc:
            print(f"❌ onay kaydı yazılamadı, birleştirilmedi: {exc}")
            return 1
        pushed = False
        try:
            push = subprocess.run(["git", "push", "origin", f"{sha}:refs/heads/{BRANCH}"], cwd=here,
                                  capture_output=True, text=True)
            pushed = push.returncode == 0
        finally:
            if not pushed:
                cancel_record(sha)
        print(push.stdout + push.stderr)
        if pushed:
            prev_file.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")
            print(f"BİRLEŞTİ {sha[:7]}; beklenen kurulum {at:%d.%m %H:%M}")
        return push.returncode
    finally:
        os.close(fd)
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
