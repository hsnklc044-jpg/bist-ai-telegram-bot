"""S178 (15.12.2026): the 21:00 summary said 'Bugün kurulum yok.' on the day v0.99.181 was installed.

quantbist.log had rotated at 03:55 (5 MB); the previous version's start line was only in quantbist.log.1, so
installs_today saw a single start line and counted nothing. build_summary must read the rotated file first.
"""

from datetime import datetime
from unittest import mock

import pytest

from core import otonom
from core.market.calendar import ISTANBUL

NOW = datetime(2026, 12, 15, 21, 4, tzinfo=ISTANBUL)
OLD = "2026-12-13 09:54:12,1 | INFO | bot.application | QuantBIST v0.99.180 Telegram bot started (x).\n"
NEW = "2026-12-15 20:47:08,8 | INFO | bot.application | QuantBIST v0.99.181 Telegram bot started (x).\n"


@pytest.fixture
def logs(tmp_path, monkeypatch):
    monkeypatch.setattr(otonom, "STOP_FILE", tmp_path / "otonom_dur.flag")
    monkeypatch.setattr(otonom, "TOOLS_DIR", tmp_path / "araclar")
    monkeypatch.setattr(otonom, "LOG_DIR", tmp_path)
    return tmp_path


def _summary():
    with mock.patch("core.reports.slo.measure", return_value=[]), \
            mock.patch("core.reports.slo.lines", return_value=[]):
        return otonom.build_summary(NOW)


def test_an_install_right_after_a_log_rotation_is_counted(logs):
    (logs / "quantbist.log.1").write_text(OLD, encoding="utf-8")
    (logs / "quantbist.log").write_text(NEW, encoding="utf-8")
    text = _summary()
    assert "Bugün kurulanlar:" in text
    assert "v0.99.181 (20:47)" in text
    assert "Bugün kurulum yok." not in text


def test_without_a_rotated_file_the_summary_is_unchanged(logs):
    (logs / "quantbist.log").write_text(OLD + NEW, encoding="utf-8")
    assert "v0.99.181 (20:47)" in _summary()


def test_a_start_only_in_the_rotated_file_today_is_still_one_install(logs):
    (logs / "quantbist.log.1").write_text(OLD + NEW, encoding="utf-8")
    (logs / "quantbist.log").write_text("2026-12-15 21:00:00,1 | INFO | x | nabız\n", encoding="utf-8")
    text = _summary()
    assert text.count("v0.99.181 (20:47)") == 1


def test_no_start_line_anywhere_means_no_install(logs):
    (logs / "quantbist.log").write_text(NEW, encoding="utf-8")
    assert "Bugün kurulum yok." in _summary()

