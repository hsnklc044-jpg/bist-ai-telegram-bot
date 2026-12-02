import json
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from unittest import mock

from core import backup
from core.reports import daily


class BackupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.target = self.root / "backups"
        self.files = [self.data / "ledger.csv", self.data / "watchlist.json", self.data / "missing.csv"]
        self.files[0].write_text("id,date\n1,2026-10-26\n", encoding="utf-8")
        self.files[1].write_text('{"1": ["THYAO.IS"]}', encoding="utf-8")

    def test_backup_contains_existing_files_and_verifies(self):
        result = backup.create_backup(self.files, target=self.target)

        self.assertEqual(result.files, ["ledger.csv", "watchlist.json"])
        self.assertEqual(sorted(backup.verify(result.path)), ["ledger.csv", "watchlist.json"])
        self.assertIn("doğrulandı", result.line())
        self.assertFalse(list(self.target.glob("*.tmp")))

    def test_nothing_to_back_up(self):
        self.assertIsNone(backup.create_backup([self.data / "none.csv"], target=self.target))

    def test_corruption_is_detected(self):
        path = backup.create_backup(self.files, target=self.target).path
        with zipfile.ZipFile(path) as zf:
            manifest = zf.read(backup.MANIFEST)
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("ledger.csv", "tampered")
            zf.writestr("watchlist.json", "{}")
            zf.writestr(backup.MANIFEST, manifest)

        with self.assertRaises(backup.BackupError):
            backup.verify(path)

    def test_rotation_keeps_newest_daily_backups(self):
        for day in range(1, 6):
            backup.create_backup(self.files, target=self.target, name=f"quantbist_2026-10-0{day}.zip")
        backup.create_backup(self.files, target=self.target, name="quantbist_before_restore_x.zip")

        with mock.patch.object(backup, "date") as fake:
            fake.today.return_value = date(2026, 10, 26)
            backup.create_backup(self.files, target=self.target, keep=3)

        names = sorted(p.name for p in self.target.glob("*.zip"))
        self.assertEqual(
            names,
            [
                "quantbist_2026-10-04.zip",
                "quantbist_2026-10-05.zip",
                "quantbist_2026-10-26.zip",
                "quantbist_before_restore_x.zip",
            ],
        )

    def test_restore_round_trip_with_safety_copy(self):
        saved = backup.create_backup(self.files, target=self.target).path
        self.files[0].write_text("id,date\n1,2026-10-26\n2,BROKEN\n", encoding="utf-8")

        names, safety = backup.restore_backup(saved, data_dir=self.data)

        self.assertEqual(names, ["ledger.csv", "watchlist.json"])
        self.assertEqual(self.files[0].read_text(encoding="utf-8"), "id,date\n1,2026-10-26\n")
        with zipfile.ZipFile(safety.path) as zf:
            self.assertIn("BROKEN", zf.read("ledger.csv").decode())
            self.assertEqual(sorted(json.loads(zf.read(backup.MANIFEST))["files"]),
                             ["ledger.csv", "watchlist.json"])

    def test_backup_dir_from_env(self):
        with mock.patch.dict("os.environ", {"BACKUP_DIR": str(self.target)}):
            self.assertEqual(backup.backup_dir(), self.target)


class DailyIntegrationTest(unittest.TestCase):
    def test_report_gets_backup_line_before_disclaimer(self):
        text = f"rapor\n\n{daily.DISCLAIMER}"
        fake = backup.Backup(path=Path("quantbist_2026-10-26.zip"), files=["ledger.csv"])

        with mock.patch("core.backup.create_backup", return_value=fake):
            out = daily._with_backup_line(text)

        self.assertTrue(out.endswith(daily.DISCLAIMER))
        self.assertIn("💾 Yedek: quantbist_2026-10-26.zip (1 dosya, doğrulandı)", out)

    def test_failed_backup_never_stops_the_report(self):
        with mock.patch("core.backup.create_backup", side_effect=OSError("disk dolu")):
            out = daily._with_backup_line(f"rapor\n\n{daily.DISCLAIMER}")

        self.assertIn("⚠️ Yedek alınamadı: disk dolu", out)

    def test_failed_report_is_announced_in_telegram(self):
        sent = []
        config = mock.Mock(bot_token="T", chat_id=42)

        with mock.patch.object(daily, "_run", side_effect=RuntimeError("Yahoo kapalı")), \
                mock.patch.object(daily, "send_telegram", side_effect=lambda *a, **k: sent.append(a)), \
                mock.patch("core.infrastructure.settings.require_bot_settings", return_value=config):
            code = daily.main(["--send"])

        self.assertEqual(code, 1)
        self.assertEqual(len(sent), 1)
        self.assertIn("hazırlanamadı", sent[0][0])
        self.assertIn("Yahoo kapalı", sent[0][0])

    def test_no_notice_without_send(self):
        with mock.patch.object(daily, "_run", side_effect=RuntimeError("x")), \
                mock.patch.object(daily, "send_telegram") as send:
            self.assertEqual(daily.main([]), 1)

        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()


class WeeklySloBackupTest(unittest.TestCase):
    """2b (12.11.2026): the Saturday SLO tables in logs/haftalik_slo/ are personal records too."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.weekly = self.root / "logs" / "haftalik_slo"
        self.weekly.mkdir(parents=True)
        (self.weekly / "2026-11-14.txt").write_text("ROBOT · 14.11\nSLO 6/7\n", encoding="utf-8")
        self.ledger = self.data / "notes.csv"
        self.ledger.write_text("id,date\n1,2026-10-26\n", encoding="utf-8")
        self.target = self.root / "backups"
        patcher = mock.patch.object(backup, "WEEKLY_SLO_DIR", self.weekly)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_daily_backup_includes_weekly_slo_files(self):
        with mock.patch.object(backup, "PERSONAL_FILES", (self.ledger,)):
            result = backup.create_backup(target=self.target)

        self.assertEqual(result.files, ["haftalik_slo/2026-11-14.txt", "notes.csv"])
        self.assertIn("haftalik_slo/2026-11-14.txt", backup.verify(result.path))

    def test_restore_puts_weekly_files_back_in_logs(self):
        with mock.patch.object(backup, "PERSONAL_FILES", (self.ledger,)):
            path = backup.create_backup(target=self.target).path
        (self.weekly / "2026-11-14.txt").unlink()

        names, _ = backup.restore_backup(path, data_dir=self.data)

        self.assertIn("haftalik_slo/2026-11-14.txt", names)
        self.assertEqual((self.weekly / "2026-11-14.txt").read_text(encoding="utf-8"), "ROBOT · 14.11\nSLO 6/7\n")
        self.assertFalse((self.data / "haftalik_slo").exists())

    def test_restore_test_reads_weekly_files(self):
        with mock.patch.object(backup, "PERSONAL_FILES", (self.ledger,)):
            path = backup.create_backup(target=self.target).path

        lines = backup.test_restore([path])

        self.assertTrue(any("haftalık SLO 2026-11-14" in line for line in lines), lines)


def test_new_append_only_records_are_backed_up():
    """Denetim 19.11 #5: K-110/K-112/K-113 records and the S2/S3 counter evidence were in neither git nor the backup."""

    from core.config.paths import DATA_DIR, LOG_DIR
    from core.reports import runs, slo
    from core.research import tahmin_defteri
    from core.screen import filtre_kayitlari

    # the writers' own names (tests may point the writers at a temp folder, so the folder is checked separately)
    expected = [DATA_DIR / tahmin_defteri.RESULTS.name, DATA_DIR / filtre_kayitlari.RECORDS.name,
                DATA_DIR / filtre_kayitlari.RESULTS.name, LOG_DIR / slo.HEARTBEATS_FILE.name, LOG_DIR / runs.RUNS_FILE.name]
    for path in expected:
        assert path in backup.PERSONAL_FILES, path


def test_s2_evidence_and_model_training_logs_are_backed_up():
    """Merkez denetimi 01.12 bulgu 6: freshness.csv, restore_tests.csv (S2 kanıtı) ve model_egitim.csv yedekte yoktu."""

    from core.config.paths import LOG_DIR
    from core.ml import training_log
    from core.reports import slo

    expected = [LOG_DIR / slo.FRESHNESS_FILE.name, LOG_DIR / slo.RESTORE_FILE.name, LOG_DIR / training_log.LOG_FILE.name]
    for path in expected:
        assert path in backup.PERSONAL_FILES, path


class LogRecordsBackupTest(unittest.TestCase):
    """logs/heartbeats.csv and logs/runs.csv go back to logs/, not to data/."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.logs = self.root / "logs"
        self.logs.mkdir()
        self.beats = self.logs / "heartbeats.csv"
        self.beats.write_text("at,pid\n2026-11-19T10:00:00+03:00,42\n", encoding="utf-8")
        self.target = self.root / "backups"
        for name, value in (("LOG_DIR", self.logs), ("WEEKLY_SLO_DIR", self.logs / "haftalik_slo")):
            patcher = mock.patch.object(backup, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_log_records_round_trip_into_logs(self):
        with mock.patch.object(backup, "PERSONAL_FILES", (self.beats,)):
            path = backup.create_backup(target=self.target).path
        self.assertIn("logs/heartbeats.csv", backup.verify(path))
        self.beats.unlink()

        names, _ = backup.restore_backup(path, data_dir=self.data)

        self.assertEqual(names, ["logs/heartbeats.csv"])
        self.assertIn("42", self.beats.read_text(encoding="utf-8"))
        self.assertFalse((self.data / "heartbeats.csv").exists())

    def test_restore_test_reads_log_records(self):
        with mock.patch.object(backup, "PERSONAL_FILES", (self.beats,)):
            path = backup.create_backup(target=self.target).path

        lines = backup.test_restore([path])

        self.assertTrue(any("heartbeats 1 satır" in line for line in lines), lines)


def test_weekly_slo_dir_is_the_saturday_writers_folder():
    from core import otonom

    assert backup.WEEKLY_SLO_DIR == otonom.WEEKLY_DIR
