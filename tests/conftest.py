import os

# before any QuantBIST import configures logging
os.environ["QUANTBIST_LOG_FILE"] = ""
# B-004 (audit 28.11.2026): in the install folder the real .env must not reach the tests. settings.py's load_dotenv
# never overwrites a set variable and "" reads as unset, so every run is the CI one (tests/test_b004_env_yalitim.py)
os.environ.update(dict.fromkeys(("BOT_TOKEN", "CHAT_ID", "USER_ID", "HC_REPORT_URL", "HC_BOT_URL", "BACKUP_DIR",
                                 "DAILY_REPORT_AT", "QUANTBIST_PRICE_SOURCE_KEY"), ""))

import pytest  # noqa: E402

from core import signals_log  # noqa: E402
from core.alerts import budget, levels  # noqa: E402
from core.analytics import levels as levels_module  # noqa: E402
from core.analytics import scenarios as scenarios_module  # noqa: E402
from core.analytics import scenarios_study  # noqa: E402
from core.backtest import expectations  # noqa: E402
from core.fundamentals import store as fundamentals  # noqa: E402
from core.infrastructure import ping  # noqa: E402
from core.market import macro, store  # noqa: E402
from core.ml import signal_filter  # noqa: E402
from core.reports import daily, forward, health, runs, slo  # noqa: E402
from core.screen import command as screen  # noqa: E402
from core.screen import subscriptions, virtual  # noqa: E402
from core.signals import panic  # noqa: E402
from tests.network_guard import no_network  # noqa: E402, F401  (B-014: autouse, no test leaves the machine)


def pytest_collection_modifyitems(config, items):
    """QB_SHUFFLE_SEED=<n>: run the tests in a seeded random order (CI's slow-machine job), so a
    test that only passes after another one, or a race a slow PC shows (D12), is caught in CI too.
    The seed is printed; the same seed gives the same order."""

    seed = os.environ.get("QB_SHUFFLE_SEED")
    if seed:
        import random

        random.Random(seed).shuffle(items)
        print(f"\ntest sırası karıştırıldı: QB_SHUFFLE_SEED={seed}")


@pytest.fixture(autouse=True)
def _book_connections_closed(monkeypatch):
    """04.11.2026: two tests left a paper-book connection open; Linux deletes an open file, Windows
    does not, so the PC's staging run failed and v0.99.48–57 were never installed. Any connection a
    test opens with core.signals.store.connect must be closed by the end of the test."""

    from core.signals import store as book

    real, opened = book.connect, []

    def tracked(*args, **kwargs):
        conn = real(*args, **kwargs)
        opened.append(conn)
        return conn

    monkeypatch.setattr(book, "connect", tracked)
    yield
    left = 0
    for conn in opened:
        try:
            conn.execute("SELECT 1")
        except Exception:  # noqa: BLE001 - closed: fine
            continue
        conn.close()
        left += 1
    if left:
        pytest.fail(f"{left} sinyal defteri bağlantısı açık kaldı (Windows'ta geçici klasör silinemez)")


@pytest.fixture(autouse=True)
def _private_run_files(tmp_path, monkeypatch):
    """Tests never touch the real report lock, logs/runs.csv or data/market.db."""

    monkeypatch.setattr(runs, "LOCK_FILE", tmp_path / ".daily.lock")
    monkeypatch.setattr(runs, "RUNS_FILE", tmp_path / "runs.csv")

    def offline(*args, **kwargs):
        raise RuntimeError("no network in tests")

    monkeypatch.setattr(health, "_http_get", offline)
    # with HC_*_URL in the user's .env, a test must never ping (a /fail would page the user)
    monkeypatch.setattr(ping, "_http_get", offline)
    monkeypatch.setattr(ping, "RETRY_WAIT", 0)
    # /performans reads the committed live reference; tests use their own or none
    monkeypatch.setattr(expectations, "EXPECTATIONS_FILE", tmp_path / "view_expectations.csv")
    # SLO records (heartbeats, freshness, restore tests) and the monitoring state stay private too
    monkeypatch.setattr(slo, "HEARTBEATS_FILE", tmp_path / "heartbeats.csv")
    monkeypatch.setattr(slo, "FRESHNESS_FILE", tmp_path / "freshness.csv")
    monkeypatch.setattr(slo, "RESTORE_FILE", tmp_path / "restore_tests.csv")
    monkeypatch.setattr(slo, "CI_LAST_FILE", tmp_path / "ci_last.json")
    from core.infrastructure import outbox as _outbox

    monkeypatch.setattr(_outbox, "OUTBOX_FILE", tmp_path / "telegram_giden.jsonl")
    from core.official import compare as _compare
    from core.official import prices as _prices

    monkeypatch.setattr(_prices, "INBOX", tmp_path / "inbox" / "bist")  # absent: no monthly reminder in tests
    monkeypatch.setattr(_prices, "OFFICIAL_DB", tmp_path / "official.db")
    from core.research import experiments as _experiments

    # S93 (1): the research report counts DSR's registered trials from the registry; a test never reads the real one
    monkeypatch.setattr(_experiments, "ROOT", tmp_path / "deneyler")
    monkeypatch.setattr(_compare, "INDEX_INBOX", tmp_path / "inbox" / "bist_endeks")
    monkeypatch.setattr(_compare, "REPORT_DIR", tmp_path)
    from core.market import trust as _trust

    monkeypatch.setattr(_trust, "SECOND_SOURCE_FILE", tmp_path / "price_second_source.json")
    from core.screen import filtre_kayitlari as _filtre

    # the morning filter record and its results file (owner's instruction #15) stay private too
    monkeypatch.setattr(_filtre, "RECORDS", tmp_path / "filtre_kayitlari.csv")
    monkeypatch.setattr(_filtre, "RESULTS", tmp_path / "filtre_sonuclari.csv")
    _trust.clear_cache()
    from core import otonom as _otonom

    monkeypatch.setattr(_otonom, "STOP_FILE", tmp_path / "otonom_dur.flag")
    monkeypatch.setattr(_otonom, "TOOLS_DIR", tmp_path / "araclar")
    from core.reports import saglik_satiri as _saglik

    monkeypatch.setattr(_saglik, "STATE_FILE", tmp_path / "saglik_satiri.json")  # S191: the 21:00 health line
    monkeypatch.setattr(slo, "RETRY_WAIT", 0)
    monkeypatch.setattr(ping, "STATE_FILE", tmp_path / "monitoring.json")
    monkeypatch.setattr(daily, "REPORT_TEXT_DIR", tmp_path / "reports")
    monkeypatch.setattr(levels, "PRICE_ALARMS_FILE", tmp_path / "price_alarms.csv")
    monkeypatch.setattr(screen, "SCREENS_FILE", tmp_path / "screens.csv")
    monkeypatch.setattr(subscriptions, "SUBSCRIPTIONS_FILE", tmp_path / "screen_subscriptions.csv")
    monkeypatch.setattr(subscriptions, "STATE_FILE", tmp_path / "screen_subscriptions_state.json")
    monkeypatch.setattr(virtual, "VIRTUAL_FILE", tmp_path / "screen_virtual.csv")
    monkeypatch.setattr(fundamentals, "FUNDAMENTALS_FILE", tmp_path / "fundamentals.csv")
    monkeypatch.setattr(scenarios_study, "CARDS_FILE", tmp_path / "scenario_cards.json")
    monkeypatch.setattr(budget, "LIMITS_FILE", tmp_path / "risk_limits.csv")
    monkeypatch.setattr(macro, "USD_FILE", tmp_path / "usdtry.csv")
    monkeypatch.setattr(macro, "CPI_LOCAL", tmp_path / "cpi_local.csv")
    monkeypatch.setattr(macro, "SECOND_FILE", tmp_path / "usd_second_source.json")
    # the weekly summary's send record stays private too
    from core.reports import weekly as _weekly

    monkeypatch.setattr(_weekly, "SENT_FILE", tmp_path / "weekly_summary_sent.txt")
    # the user's event calendar (/takvim) stays private too
    from core.reports import events as _events

    monkeypatch.setattr(_events, "EVENTS_FILE", tmp_path / "events.csv")
    # M32 re-validation D7: no test may lock the real bot with data/panic.lock
    monkeypatch.setattr(panic, "PANIC_FILE", tmp_path / "panic.lock")
    # /tara ai retrains a stale live model (M31-13); the retrain must not land in the real logs/
    monkeypatch.setattr(signal_filter, "model_file", lambda: tmp_path / "signal_model.joblib")
    from core.ml import training_log as _training_log

    monkeypatch.setattr(_training_log, "LOG_FILE", tmp_path / "model_egitim.csv")
    monkeypatch.setattr(macro, "_second_fetch", offline)
    monkeypatch.setattr(macro, "_http_get", offline)
    monkeypatch.setattr(levels_module, "_log_file", lambda: tmp_path / "levels_log.csv")
    monkeypatch.setattr(scenarios_module, "log_file", lambda: tmp_path / "scenarios_log.csv")
    # every signal_log write that does not name its file (e.g. /tara through the bot) stays private
    monkeypatch.setattr(signals_log, "SIGNAL_LOG_FILE", tmp_path / "signal_log.csv")
    monkeypatch.setattr(forward, "SIGNAL_LOG_FILE", tmp_path / "signal_log.csv")  # daily and elimination records
    monkeypatch.setattr(screen.C, "CACHE_FILE", tmp_path / "screen_cards.json")
    monkeypatch.setattr(screen.C, "TRIALS_FILE", tmp_path / "screen_trials.csv")
    screen.C._MEMORY.clear()
    screen.C._SESSIONS.clear()

    previous = store._db_path
    store.configure(tmp_path / "market.db")
    yield
    store.configure(previous)


# The whole run must leave the real data/, logs/, docs/ and reports/ folders (and on CI the tools folder's cikti/) as it found them:
# nothing created, changed or deleted (tests/write_guard.py, tests/test_write_guard.py; B-020: it used to be data/ and logs/ only).
from tests.write_guard import changes, real_folders, snapshot, violation_message  # noqa: E402

_FOLDERS = real_folders()  # once: both snapshots compare the same folders, whatever a test does to TOOLS_DIR meanwhile
_BEFORE = snapshot(_FOLDERS)


def pytest_sessionfinish(session, exitstatus):
    found = changes(_BEFORE, snapshot(_FOLDERS))
    if found:
        # ASCII only: the Windows runner's console is cp1252 and a Turkish file name used to crash this line
        print(violation_message(found, _FOLDERS).encode("ascii", "backslashreplace").decode("ascii"))
        session.exitstatus = 1
