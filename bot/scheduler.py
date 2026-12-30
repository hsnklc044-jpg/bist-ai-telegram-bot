"""
QuantBIST
In-bot daily report, for servers.

On a server the bot itself sends the after-close report, so one process
owns data/ (no second program writing the ledger at the same time).
It is off unless DAILY_REPORT_AT is set, because on a Windows PC the
scheduled task (scripts/register_daily_task.ps1) already sends it and
the report would arrive twice. If both are on anyway, the report lock
and logs/runs.csv (core/reports/runs.py) keep it to one run and one
message per data day.

    DAILY_REPORT_AT=18:30     # Istanbul time, weekdays
"""

from __future__ import annotations

import asyncio
import html
import os
from datetime import time, timedelta

from telegram.ext import Application, ContextTypes

from core.infrastructure.logger import get_logger
from core.market import trust
from core.market.calendar import ISTANBUL, now_istanbul

logger = get_logger(__name__)

ENV = "DAILY_REPORT_AT"
WEEKDAYS = (1, 2, 3, 4, 5)  # python-telegram-bot: 0 = Sunday
JOB_NAME = "daily_report"
CATCHUP_JOB = "daily_report_catchup"
CATCHUP_AFTER = 60  # seconds after start: a restart after 18:30 still sends the missed report

# After the report should have gone out (by either scheduler), check the
# run log and tell the user if it did not. Silent when everything is fine.
WATCH_AT = time(20, 0, tzinfo=ISTANBUL)
WATCH_JOB = "report_watch"

# python-telegram-bot lets a job start at most 1 second late; after sleep or a late internet the
# day's run was skipped silently. A daily job may now start up to 4 hours late, once.
LATE_START = {"misfire_grace_time": 4 * 3600, "coalesce": True}
# S238 (30.12.2026): three repeating jobs still had the 1 second; on a busy PC seven runs were skipped in 40 minutes.
# The tolerance stays under the job's own interval: a run that would start after the next one is due is dropped.
LATE_HOURLY = {"misfire_grace_time": 1800, "coalesce": True}
LATE_5_MIN = {"misfire_grace_time": 240, "coalesce": True}

# B-036 (audit 28.11.2026): 24.11 the PC slept on battery 13:45-19:57:58, the 20:00 check alarmed at 20:00:16 and the
# report went at 20:04 (the Windows task's StartWhenAvailable). Right after a wake-up the check runs once more later.
WAKE_GAP = timedelta(minutes=15)  # no heartbeat this long (the bot beats every 5 minutes): the PC was asleep or off
WAKE_WAIT = timedelta(minutes=15)  # a gap that ended this recently: the check waits this long, once
WATCH_AFTER_WAKE_JOB = "report_watch_after_wake"


def report_time(raw: str | None = None) -> time | None:
    """DAILY_REPORT_AT as an Istanbul time; None when unset."""

    raw = (os.getenv(ENV, "") if raw is None else raw).strip()

    if not raw:
        return None

    try:
        hour, minute = (int(part) for part in raw.split(":"))
        return time(hour, minute, tzinfo=ISTANBUL)
    except ValueError as exc:
        raise ValueError(f"{ENV} must look like 18:30, got {raw!r}.") from exc


async def daily_report_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    from core.reports import daily

    code = await asyncio.to_thread(daily.main, ["--send", "--log-dir", "logs"])

    if code:
        logger.error("Scheduled daily report failed; see logs/daily_<date>.log")


def schedule_daily_report(app: Application, at: time | None = None) -> bool:
    """Register the weekday job. Returns False when it stays off."""

    at = at or report_time()

    if at is None:
        return False

    if app.job_queue is None:
        logger.warning(
            "%s is set but the JobQueue is missing; install python-telegram-bot[job-queue].",
            ENV,
        )
        return False

    app.job_queue.run_daily(daily_report_job, time=at, days=WEEKDAYS, name=JOB_NAME, job_kwargs=LATE_START)
    # like the Windows task's StartWhenAvailable: one run at start; it sends nothing when the
    # latest data day already went out, and is held off by the lock if a report is running
    app.job_queue.run_once(daily_report_job, when=CATCHUP_AFTER, name=CATCHUP_JOB, job_kwargs=LATE_START)
    logger.info("Daily report scheduled for %s (Istanbul), weekdays.", at.strftime("%H:%M"))

    return True


# what a problem means for the user and what to do, per check
GUIDANCE = {
    "Günlük rapor": ("günün raporu ve canlı ölçüm kaydı eksik kalır",
                     "bilgisayar açık mı, Windows görevi çalıştı mı: logs/runs.csv ve logs/daily_<tarih>.log"),
    "Fiyat verisi": ("rapor ve uyarılar eski fiyatlarla hesaplanır", "internet bağlantısı; ertesi gün kendiliğinden düzelir"),
    "Fiyat veritabanı": ("fiyatlar okunamayabilir", "botu durdurup son market.db yedeğini geri yükleyin"),
    "Canlı ölçüm kaydı": ("canlı ölçümün örneklemi bozulur", "/performans 'Kayıt sağlığı' satırına bakın"),
    "Sanal hesap kaydı": ("sanal hesap izlenemez", "data/equity_log.csv dosyasını kontrol edin"),
    "Veri şeması": ("kayıtlar bu sürümle okunamaz", "güncellemeyi geri alın; dosyaları değiştirmeyin"),
    "Kişisel dosyalar": ("portföy, emir veya takip listesi hesaplanamaz; dosyaya dokunulmaz",
                         "mesajdaki satırı düzeltin ya da python -m core.backup --list ile yedekten geri yükleyin"),
    "Yedek": ("bir arızada kişisel kayıtlar kaybolabilir", "python -m core.backup ve BACKUP_DIR klasörü"),
    "Disk": ("yedek ve kayıtlar yazılamayabilir", "diskte yer açın"),
    "Tatil takvimi": ("tatil günleri eksik rapor sayılabilir", "data/bist_holidays.csv'yi güncelleyin"),
    "Model doğrulama": ("doğrulanmamış ya da süresi geçmiş bir modelin sayılarına güvenilir",
                        "docs/validation/ ve MAINTENANCE.md (yeniden doğrulama)"),
    "Makro veri": ("reel ve dolar bazlı sonuçlar eski veriyle hesaplanır",
                   "akşam raporu TCMB'den kendiliğinden tamamlar; internet bağlantısı, python -m core.market.macro"),
    "GitHub araştırması": ("haftalık araştırma sonucu yok", "GitHub Actions > Research"),
    "Bakım takvimi": ("endeks listesi ya da Python sürümü eskir; araştırma ve rapor yanlış hisseleri kullanır",
                      "docs/MAINTENANCE.md (bakım takvimi)"),
    "Dışarıdan izleme": ("bilgisayar kapalıyken ya da bot dururken kimse uyarılmaz",
                         "OPERATIONS §7; .env'deki HC_REPORT_URL ve HC_BOT_URL, internet bağlantısı"),
    "Veri kalitesi": ("şüpheli ya da eski fiyatlı hisselerde rapor, tarama ve seviye sonuçları yanlış olabilir, "
                      "otomatik düzeltme yapılmaz",
                      "satırdaki hisse ve günü KAP'ta kontrol edin; doğrulanan işlemi data/corporate_actions.csv'ye, "
                      "gerçek hareketi data/candle_exceptions.csv'ye kaynağıyla ekleyin"),
    "Telegram botu": ("komutlar ve 20:00 kontrolü çalışmaz",
                      "PowerShell: Start-ScheduledTask \"QuantBIST Bot\" (elle python main.py açmayın)"),
}
# severity of a KRİTİK state per check; a UYARI is one level lower
SEVERITY = {
    "Fiyat veritabanı": "KRİTİK", "Veri şeması": "KRİTİK", "Kişisel dosyalar": "KRİTİK", "Günlük rapor": "YÜKSEK", "Yedek": "YÜKSEK",
    "Canlı ölçüm kaydı": "YÜKSEK", "Telegram botu": "YÜKSEK", "Disk": "YÜKSEK", "Fiyat verisi": "ORTA",
    "Sanal hesap kaydı": "ORTA", "Tatil takvimi": "DÜŞÜK", "Makro veri": "DÜŞÜK", "Model doğrulama": "DÜŞÜK", "GitHub araştırması": "DÜŞÜK", "Dışarıdan izleme": "DÜŞÜK", "Bakım takvimi": "ORTA",
    "Veri kalitesi": "ORTA",
}
LEVELS = ["KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK"]


def severity(check) -> str:
    from core.reports.health import CRIT

    level = SEVERITY.get(check.name, "ORTA")
    if check.state != CRIT:
        level = LEVELS[min(LEVELS.index(level) + 1, len(LEVELS) - 1)]
    return level


ALERT_STATE = "alerts_sent.json"
# an unverifiable report and (S6/S11, the owner's yes of 28.11.2026) a lost GitHub access are problems; other unknowns
# only show in /durum
ALERT_ON_UNKNOWN = {"Günlük rapor", "GitHub araştırması"}
ONE_LINE_ON_UNKNOWN = {"GitHub araştırması"}  # the owner's words: "tek satır gitsin"
REPEAT_AFTER_DAYS = 3


def _alert_text(check, now) -> str:
    from core.reports.health import LABELS, UNKNOWN

    impact, action = GUIDANCE.get(check.name, ("", "/durum"))
    if check.state == UNKNOWN and check.name in ONE_LINE_ON_UNKNOWN:
        return f"{check.line()} · yapılacak: {action}"
    return (
        f"{check.state} {LABELS[check.state]} · {check.name} · önem: {severity(check)}\n"
        f"Tespit: {now:%d.%m.%Y %H:%M} · {check.text}\n"
        f"Etkisi: {impact}\n"
        f"Otomatik işlem: yok (bot yalnızca bildirir)\n"
        f"Yapılacak: {action}"
    )


def _sent_alerts(path) -> dict:
    import json

    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, ValueError):
        return {}


def _write_sent_alerts(path, sent: dict) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sent, indent=1), encoding="utf-8")


def _alert_keys(check) -> list[str]:
    """S124: one key per problem, "name|state|problem" (Check.problem_keys), so that a problem that goes on never hides
    a new one of the same check. Up to v0.99.200 the key was "name|state"."""

    return [f"{check.name}|{check.state}|{problem}" for problem in check.problem_keys()]


def due_alerts(checks, now, state_path, mark: bool = True) -> list:
    """Checks to send now: those with a problem that is new or was last sent REPEAT_AFTER_DAYS or more ago.
    B-002 (audit 28.11.2026): the 20:00 job passes mark=False and marks each alert with mark_sent only after
    Telegram took it. The state file is written only when it changed."""

    from datetime import date
    from pathlib import Path

    from core.reports.health import CRIT, UNKNOWN, WARN

    path = Path(state_path)
    sent = _sent_alerts(path)
    before = dict(sent)
    due = []
    for check in checks:
        if check.state not in (CRIT, WARN) and not (check.state == UNKNOWN and check.name in ALERT_ON_UNKNOWN):
            continue
        keys = _alert_keys(check)
        # a file from before S124 does not say which problems went out: the open ones take its date, once
        old = sent.pop(f"{check.name}|{check.state}", None)
        if old is not None:
            sent = {**dict.fromkeys(keys, old), **sent}
        if any(k not in sent or (now.date() - date.fromisoformat(sent[k])).days >= REPEAT_AFTER_DAYS for k in keys):
            due.append(check)
            if mark:
                sent.update(dict.fromkeys(keys, now.date().isoformat()))
    # a solved problem may alert again as soon as it comes back (written at once: it never holds an alert back)
    current = {key for c in checks for key in _alert_keys(c)}
    sent = {k: v for k, v in sent.items() if k in current}
    if sent != before:
        _write_sent_alerts(path, sent)
    return due


def mark_sent(check, now, state_path) -> None:
    """B-002: an alert counts as sent only once Telegram took it; with it every problem in its text (S124)."""

    from pathlib import Path

    path = Path(state_path)
    sent = _sent_alerts(path)
    sent.update(dict.fromkeys(_alert_keys(check), now.date().isoformat()))
    _write_sent_alerts(path, sent)


def just_woke_up(now, path=None) -> bool:
    """B-036: the latest heartbeat gap of WAKE_GAP or more (logs/heartbeats.csv) ended WAKE_WAIT or less before `now`.
    A gap still open at `now` ends now (the job runs, so the PC is awake). No record: False, the check runs as before."""

    from itertools import pairwise
    from pathlib import Path

    from core.reports import slo

    path = Path(path or slo.HEARTBEATS_FILE)
    try:
        rows = slo._rows(path) if path.exists() else []
        beats = sorted(t for r in rows if (t := slo._when(r.get("at"))) and t <= now)
    except Exception:  # noqa: BLE001 - an unreadable record never holds the check back
        logger.warning("Heartbeat record unreadable; the health watch runs at once", exc_info=True)
        return False
    if not beats:
        return False
    return any(end - start >= WAKE_GAP and now - end <= WAKE_WAIT for start, end in pairwise([*beats, now]))


async def report_watch_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Weekday 20:00: all health checks; each problem is sent once, repeated only after 3 days (S124: per problem).
    B-002: an alert is marked only after it went out, and one that fails never stops the next one.
    B-036: right after a wake-up nothing is checked yet; the check runs once WAKE_WAIT later, and that run never waits."""

    from core.config.paths import LOG_DIR
    from core.infrastructure import outbox
    from core.reports.health import health_checks

    now = now_istanbul()
    if getattr(context.job, "name", None) != WATCH_AFTER_WAKE_JOB and await asyncio.to_thread(just_woke_up, now):
        later = now + WAKE_WAIT
        context.job_queue.run_once(report_watch_job, when=later, name=WATCH_AFTER_WAKE_JOB,
                                   chat_id=context.job.chat_id, job_kwargs=LATE_START)
        logger.info("Health watch: the PC has just woken up; the check runs at %s (B-036).", f"{later:%H:%M}")
        return
    checks = await asyncio.to_thread(health_checks, now)
    state = LOG_DIR / ALERT_STATE
    failed = None
    for check in due_alerts(checks, now, state, mark=False):
        logger.warning("Health watch: %s | %s", check.name, check.text)
        try:
            with outbox.source("sağlık uyarısı"):
                await context.bot.send_message(context.job.chat_id, _alert_text(check, now))
        except Exception as exc:  # noqa: BLE001 - not marked, so due again at the next run; raised below
            failed = failed or exc
            continue
        mark_sent(check, now, state)
    if failed:
        raise failed  # to the error handler as before (bot/handlers.on_error: a network failure is a WARNING)


SIGNAL_TRACK_JOB = "signal_track"


async def signal_track_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """K-65: every hour of the session, the paper signals are followed on hourly candles."""

    from core.market.calendar import now_istanbul
    from core.signals import live

    now = now_istanbul()
    if not live.in_session(now):
        return
    lines = await _guarded(context, "saatlik takip", lambda: live.track(now.date(), strict=True))
    if lines:
        with trust.data_message():
            await context.bot.send_message(context.job.chat_id, "\n".join(lines))


async def _guarded(context, name: str, fn):
    """v0.99.49: transient errors retried with backoff (2, 4, 8, 16 s); when all fail, one JSON
    critical alert per job and error type in 6 hours. Never raises: the bot keeps running."""

    from core.infrastructure import retry

    try:
        return await retry.retry(fn, name=name)
    except retry.RetryExhausted as exc:
        now = now_istanbul()
        chat = getattr(getattr(context, "job", None), "chat_id", None)
        if chat and retry.should_alert(exc, now, mark=False):
            from core.infrastructure import outbox

            with outbox.source("sağlık uyarısı"):
                await context.bot.send_message(chat, f"🚨 KRİTİK: {name} 5 denemede de çalışmadı; bot çalışmaya "
                                                     f"devam ediyor.\n{retry.payload(exc, now)}")
            retry.mark_alerted(exc, now)  # only after Telegram took it (the same rule as audit B-002)
    except Exception:  # noqa: BLE001 - a bug: logged with its trace, the bot keeps running
        logger.exception("Job failed | %s", name)
    return None


def schedule_signal_tracking(app: Application, chat_id: int) -> bool:
    """Hourly paper-signal tracking during the session (does nothing while no book exists)."""

    if app.job_queue is None:
        return False
    app.job_queue.run_repeating(signal_track_job, interval=3600, first=120, name=SIGNAL_TRACK_JOB, chat_id=chat_id,
                                job_kwargs=LATE_HOURLY)
    return True


BACKUP_JOB = "backup_catch_up"
BACKUP_AT = time(21, 0, tzinfo=ISTANBUL)  # after the 18:30 report and the 20:00 watch


async def backup_catch_up_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """v0.99.33: a session day never ends without a backup, even when the report did not run."""

    from core import backup
    from core.market.calendar import now_istanbul

    try:
        from core.infrastructure.retry import retry

        made = await retry(lambda: backup.catch_up(now_istanbul().date()), name="yedek")
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this; the user is told (K-70)
        logger.exception("Backup catch-up failed")
        text = (f"⚠️ Yedek alınamadı (21:00 kontrolü): {type(exc).__name__}: {str(exc)[:200]}. "
                "Günün yedeği yok; /durum'un Yedek satırı bunu gösterir. Diski ve OneDrive klasörünü kontrol edin.")
    else:
        if not made:
            return  # the report already took it, or no session today
        logger.info("Backup caught up by the bot | %s", made.path.name)
        text = (f"💾 Günün yedeğini 18:30 raporu almamıştı; bot 21:00'de aldı: {made.path.name} "
                f"({len(made.files)} dosya, doğrulandı). Raporun neden çalışmadığına logs/runs.csv'den bakın.")
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if chat:
        await context.bot.send_message(chat, text)


def schedule_backup_catch_up(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_daily(backup_catch_up_job, time=BACKUP_AT, days=WEEKDAYS, name=BACKUP_JOB,
                            job_kwargs=LATE_START, chat_id=chat_id)
    return True


HEALTH_JOB = "portfolio_health"
HEALTH_AT = time(10, 0, tzinfo=ISTANBUL)
SATURDAY = (6,)  # python-telegram-bot: 0 = Sunday


async def portfolio_health_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Road plan part 2: the weekly portfolio health report, Saturday morning."""

    from core.reports import portfolio_health

    try:
        text = await asyncio.to_thread(portfolio_health.report)
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this; the user is told (K-70)
        logger.exception("Portfolio health report failed")
        text = f"⚠️ Haftalık portföy sağlık raporu hazırlanamadı: {type(exc).__name__}: {str(exc)[:200]}"
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if chat:
        with trust.data_message():
            await context.bot.send_message(chat, text)


def schedule_portfolio_health(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_daily(portfolio_health_job, time=HEALTH_AT, days=SATURDAY, name=HEALTH_JOB,
                            job_kwargs=LATE_START, chat_id=chat_id)
    return True


WEEKLY_JOB = "weekly_summary"
WEEKLY_AT = time(18, 0, tzinfo=ISTANBUL)
SUNDAY = (0,)  # python-telegram-bot: 0 = Sunday


async def weekly_summary_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Road plan part 4: the weekly operations summary (version, SLO, the latest DR drill), Sunday 18:00."""

    from core.reports import weekly

    try:
        text = await asyncio.to_thread(weekly.summary)
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this; the user is told (K-70)
        logger.exception("Weekly summary failed")
        text = f"⚠️ Haftalık işletme özeti hazırlanamadı: {type(exc).__name__}: {str(exc)[:200]}"
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if chat:
        await context.bot.send_message(chat, text)
        try:  # only a message that went out counts as sent (the Monday watch reads this)
            weekly.record_sent(now_istanbul())
        except OSError:
            logger.exception("Weekly summary send record failed")


MORNING_JOB = "morning_screens"
MORNING_AT = time(9, 30, tzinfo=ISTANBUL)
WEEKDAYS = (1, 2, 3, 4, 5)  # python-telegram-bot: 0 = Sunday


async def morning_screens_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """The subscribed screens' full lists before the session opens; holidays and the locks send nothing."""

    from core.screen import subscriptions

    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if not chat:
        return
    try:
        messages = await asyncio.to_thread(subscriptions.morning, now_istanbul().date())
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this; the user is told
        logger.exception("Morning screens failed")
        messages = [html.escape(f"⚠️ Sabah aday listesi hazırlanamadı: {type(exc).__name__}: {str(exc)[:200]}")]
    with trust.data_message():  # owner's instruction #15: HTML, the table in <pre>; the data line on the first
        for text in messages:
            try:  # one part that cannot be sent never loses the others
                await context.bot.send_message(chat, text, parse_mode="HTML")
            except Exception:  # noqa: BLE001
                logger.exception("Morning screens message part not sent")


def schedule_morning_screens(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_daily(morning_screens_job, time=MORNING_AT, days=WEEKDAYS, name=MORNING_JOB,
                            job_kwargs={"misfire_grace_time": 1800, "coalesce": True}, chat_id=chat_id)
    return True


WEEKLY_WATCH_JOB = "weekly_summary_watch"
WEEKLY_WATCH_AT = time(9, 0, tzinfo=ISTANBUL)
MONDAY = (1,)


async def weekly_watch_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Monday 09:00: the Sunday summary was not sent -> say so (a summary cannot report its own absence)."""

    from core.reports import weekly

    try:
        text = weekly.missing_warning(now_istanbul())
    except Exception:  # noqa: BLE001
        logger.exception("Weekly summary watch failed")
        return
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if text and chat:
        await context.bot.send_message(chat, text)


def schedule_weekly_summary(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_daily(weekly_summary_job, time=WEEKLY_AT, days=SUNDAY, name=WEEKLY_JOB,
                            job_kwargs=LATE_START, chat_id=chat_id)
    app.job_queue.run_daily(weekly_watch_job, time=WEEKLY_WATCH_AT, days=MONDAY, name=WEEKLY_WATCH_JOB,
                            job_kwargs=LATE_START, chat_id=chat_id)
    return True


OTONOM_JOB = "otonom_summary"
OTONOM_AT = time(21, 0, tzinfo=ISTANBUL)


async def otonom_summary_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """10.11.2026: one information message a day on the autonomous development (installs, rollbacks, SLOs)."""

    from core import otonom

    now, built = now_istanbul(), True
    try:
        text = await asyncio.to_thread(otonom.build_summary, now)
    except Exception as exc:  # noqa: BLE001 - a summary never stops the bot, nor the S4 decision below (S226)
        logger.exception("Autonomous summary failed")
        built = False
        text = f"⚠️ {now:%d.%m} robot özeti hazırlanamadı ({type(exc).__name__}); ayrıntı log dosyasında."
    if now.weekday() == 5:  # K-93 (3), (7): the Saturday row of the weekly series
        try:
            text += "\n" + "\n".join(await asyncio.to_thread(_weekly_series_lines, now))
        except Exception:  # noqa: BLE001 - the series never stops the summary
            logger.exception("Weekly SLO series could not be written")
    try:
        if built:  # the week's table is never a text without its table
            otonom.save_weekly(now, text)
    except OSError:
        logger.exception("Weekly SLO table could not be written")
    problems = None
    try:  # K-93 (1), (4): the live first decision and the S5 notice, each written once
        from core.reports import s4_decision

        problems = s4_decision.Problems()  # A5 (7): at most one ERROR line an evening from the S4 path
        extra = await asyncio.to_thread(s4_decision.run, now.date(), problems)
    except Exception as exc:  # noqa: BLE001
        if problems is None:
            logger.exception("S4 decision check failed")
        else:
            problems.add(f"S4 decision check failed ({type(exc).__name__}: {exc})", exc)
        extra = []
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    failed = None
    try:
        if chat:
            from telegram.error import BadRequest, NetworkError

            from core.infrastructure import outbox

            try:  # B-002: a summary that is not sent never holds back the S4 messages
                # its own label: the health line's next window begins at a real summary (S226)
                with outbox.source("robot özeti" if built else "robot özeti (hazırlanamadı)"):
                    await context.bot.send_message(chat, text)
            except Exception as exc:  # noqa: BLE001 - raised below
                failed = exc
            summary_went = failed is None
            waiting = []  # S4 messages not sent on an evening whose summary failed too
            with outbox.source("S4 kararı"):
                for key, message in extra:  # A5: rebuilt from the record files; a sent one gets its marker
                    try:
                        await context.bot.send_message(chat, message)
                    except Exception as exc:  # noqa: BLE001 - no marker: the next evening sends it again
                        why = f"{type(exc).__name__}: {exc}"
                        if not summary_went:
                            # audit 23.12 F1, F3: the summary's own line (bot/handlers.on_error) marks the evening;
                            # whatever this failure is ('Chat not found' included) it is no second ERROR line
                            waiting.append(f"{key.name} ({why})")
                        elif isinstance(exc, BadRequest) and "message is not modified" not in str(exc).lower():
                            # A5 (5): the chat took the summary, so Telegram refuses this message itself, for good
                            s4_decision.set_aside(key, message, exc, now.date(), problems)
                        elif isinstance(exc, NetworkError):  # B-060: a WARNING in on_error ('not modified' too)
                            failed = failed or exc
                        else:  # Forbidden, RetryAfter, anything else: one line of the evening's ERROR
                            problems.add(f"{key.name} gönderilemedi ({why}); yarın yeniden denenir", exc)
                        continue
                    s4_decision.mark_sent(key, problems)
            if waiting:  # a WARNING does not close the gate (row 2 counts ERROR lines); a normal evening writes none
                logger.warning("S4 bildirimi gönderilemedi, robot özeti de gitmedi: %s; işaret yok, yarın yeniden "
                               "gönderilir", "; ".join(waiting))
    finally:
        if problems is not None:
            problems.write()
    if failed:
        raise failed  # to the error handler as before (bot/handlers.on_error: a network failure is a WARNING)


def _weekly_series_lines(now) -> list[str]:
    from core.reports import slo, weekly_series

    weekly_series.backfill()  # saved Saturdays before the series existed (14.11.2026)
    weekly_series.record(now, slo.measure(now))
    return weekly_series.summary_lines(weekly_series.read())


def schedule_otonom_summary(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None or chat_id is None:
        return False
    app.job_queue.run_daily(otonom_summary_job, time=OTONOM_AT, name=OTONOM_JOB, job_kwargs=LATE_START,
                            chat_id=chat_id)
    return True


INBOX_JOB = "fundamentals_inbox"


async def fundamentals_inbox_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """v0.99.50: CSV files the user dropped into data/inbox/temel are imported and reported."""

    from core.fundamentals import inbox

    try:
        results = await asyncio.to_thread(inbox.process)
    except Exception:  # noqa: BLE001 - the bot never stops on this
        logger.exception("Fundamentals inbox failed")
        return
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    for result in results:
        if chat:
            await context.bot.send_message(chat, inbox.message(result))


def schedule_fundamentals_inbox(app: Application, chat_id: int | None = None) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_repeating(fundamentals_inbox_job, interval=300, first=60, name=INBOX_JOB, chat_id=chat_id,
                                job_kwargs=LATE_5_MIN)
    return True


MACRO_JOB = "macro_refresh"


async def macro_refresh_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """v0.99.32: the USD/TRY rate no longer waits for the 18:30 report (it stuck at 23.10.2026)."""

    from core.market import macro
    from core.market.calendar import now_istanbul

    await asyncio.to_thread(macro.refresh_usd, now_istanbul().replace(tzinfo=None))


def schedule_macro_refresh(app: Application) -> bool:
    """Every hour the bot asks TCMB for the bulletins the cache is missing (none when it is complete)."""

    if app.job_queue is None:
        return False
    app.job_queue.run_repeating(macro_refresh_job, interval=3600, first=300, name=MACRO_JOB, job_kwargs=LATE_HOURLY)
    return True


LEDGER_JOB = "prediction_ledger"
LEDGER_AT = time(19, 15, tzinfo=ISTANBUL)  # after the 18:30 report has stored the day's closes


async def prediction_ledger_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """K-112: weekday evening, due rows of the prediction ledger are marked from daily closes (K-110 rules).
    Owner's instruction #15: the same job fills the filter record's 20-session results (log only, no message;
    a failure there never stops the ledger)."""

    from core.market.calendar import now_istanbul
    from core.research import tahmin_defteri
    from core.screen import filtre_kayitlari

    today = now_istanbul().date()
    try:
        filled = await asyncio.to_thread(filtre_kayitlari.fill_results, today)
        for line in filled or []:
            logger.info("Filtre sonucu yazıldı: %s", line)
    except Exception:  # noqa: BLE001 - the filter record never stops the job
        logger.exception("Filter results failed")
    lines = await _guarded(context, "tahmin defteri", lambda: tahmin_defteri.daily(today))
    if lines:
        from core.infrastructure import outbox

        with outbox.source("tahmin defteri"):
            await context.bot.send_message(context.job.chat_id, tahmin_defteri.message(lines))


def schedule_prediction_ledger(app: Application, chat_id: int) -> bool:
    if app.job_queue is None:
        return False
    app.job_queue.run_daily(prediction_ledger_job, time=LEDGER_AT, days=WEEKDAYS, name=LEDGER_JOB, chat_id=chat_id,
                            job_kwargs=LATE_START)
    return True


OFFICIAL_JOB = "official_prices"


def official_message(result) -> str | None:
    """Only when something was read or refused; nothing on a quiet night."""

    if not result.files:
        return None
    lines = [f"📥 Borsa İstanbul gün sonu dosyaları: {result.files - len(result.rejected)} dosya okundu"]
    if result.rejected:
        lines.append(f"⚠️ {len(result.rejected)} dosya okunamadı: " + "; ".join(r.split(':')[0] for r in result.rejected[:3]))
        lines.append("Ayrıntı: python -m core.official.prices --durum")
    return "\n".join(lines)


async def official_prices_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """K: the official monthly files the user dropped into data/inbox/bist; the first fill and then only new
    months, at night (never at bot start or during the 18:00–20:00 report window)."""

    from core.official import prices, status

    try:
        result = await asyncio.to_thread(prices.import_folder)
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this
        logger.exception("Official prices import failed")
        status.record_run(error=f"fiyat: {type(exc).__name__}: {exc}")  # Ö39: shown in /durum
        return
    errors = []
    try:  # K madde 8: the index folders
        from core.official import indices

        index_result = await asyncio.to_thread(indices.import_folder)
        result.files += index_result.files
        result.rows += index_result.rows
        result.rejected += index_result.rejected
    except Exception as exc:  # noqa: BLE001 - the bot never stops on this
        logger.exception("Official indices import failed")
        errors.append(f"endeks: {type(exc).__name__}: {exc}")
    try:  # K madde 2 and 8: last closed month, Yahoo against the official closes and XU100
        from core.official import compare

        await asyncio.to_thread(compare.yahoo_check, now_istanbul())
        await asyncio.to_thread(compare.yahoo_index_check, now_istanbul())
    except Exception:  # noqa: BLE001
        logger.exception("Official check of Yahoo failed")
    status.record_run(result, "; ".join(errors) or None)
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    text = official_message(result)
    if chat and text:
        await context.bot.send_message(chat, text)


def schedule_official_prices(app: Application, chat_id: int | None = None) -> bool:
    from core.official.prices import IMPORT_AT

    if app.job_queue is None:
        return False
    # B-036, CAN-12: with the 1 s default a PC asleep at 02:30 skipped the night's import; LATE_START runs it once on
    # a wake-up by 06:30 (never at bot start: the next run is always the coming 02:30)
    app.job_queue.run_daily(official_prices_job, time=IMPORT_AT.replace(tzinfo=ISTANBUL), name=OFFICIAL_JOB,
                            chat_id=chat_id, job_kwargs=LATE_START)
    return True


HEARTBEAT_JOB = "heartbeat"


async def heartbeat_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    from core.infrastructure import ping
    from core.reports.health import write_heartbeat

    await asyncio.to_thread(write_heartbeat)
    url = ping.address(ping.BOT_ENV)
    if url:  # outside monitoring (Healthchecks.io): an alarm when the bot stops, even with the PC off
        await asyncio.to_thread(ping.ping, url, name=ping.BOT_ENV)


def schedule_heartbeat(app: Application) -> bool:
    """Every 5 minutes the bot writes logs/heartbeat.txt; the daily report checks it."""

    if app.job_queue is None:
        return False
    # Ö63: the default 1 s grace skipped a heartbeat started 1.2 s late (17.11 08:30:45); < interval, merged
    app.job_queue.run_repeating(heartbeat_job, interval=300, first=5, name=HEARTBEAT_JOB,
                                job_kwargs={"misfire_grace_time": 240, "coalesce": True})
    return True


POWER_JOB = "power_watch"
_power_watch = None


async def power_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Repair queue 1 (25.11.2026): tell the owner once when the PC is on a low battery (core.infrastructure.power).
    B-002: the warning is used up only after it went out; one that failed goes at the next look."""

    from core.infrastructure import power

    global _power_watch
    if _power_watch is None:
        _power_watch = power.PowerWatch()
    ac_line, percent = await asyncio.to_thread(power.read_status)
    text = _power_watch.due(ac_line, percent, now_istanbul())
    if text is None:
        return
    logger.warning("Power watch: %s", text)
    chat = getattr(getattr(context, "job", None), "chat_id", None)
    if chat:
        await context.bot.send_message(chat, text)
    _power_watch.mark_sent(percent)


def schedule_power_watch(app: Application, chat_id: int | None = None) -> bool:
    """Every 15 minutes the bot looks at the power state."""

    if app.job_queue is None:
        return False
    app.job_queue.run_repeating(power_job, interval=900, first=90, name=POWER_JOB, chat_id=chat_id,
                                job_kwargs={"misfire_grace_time": 600, "coalesce": True})
    return True


def schedule_report_watch(app: Application, chat_id: int) -> bool:
    """Weekday 20:00 check that today's report went out."""

    if app.job_queue is None:
        return False

    app.job_queue.run_daily(report_watch_job, time=WATCH_AT, days=WEEKDAYS, name=WATCH_JOB, chat_id=chat_id,
                            job_kwargs=LATE_START)
    return True


__all__ = ["CATCHUP_JOB", "ENV", "report_time", "schedule_daily_report", "schedule_heartbeat", "schedule_power_watch", "schedule_report_watch",
           "schedule_signal_tracking"]
