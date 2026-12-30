"""CLAUDE.md, the four skills and the release gate (10.11.2026). CLAUDE.md's hard limits must be the same as
CHARTER's K-54 list; every SKILL.md must be valid; the gate's pure rules are checked with small examples."""

import importlib.util
import re
import unittest
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("olgunluk", "siradaki-is", "surum-kapisi", "on-kayit", "robot")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def gate():
    spec = importlib.util.spec_from_file_location("surum_kapisi", ROOT / "scripts" / "surum_kapisi.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ClaudeMdTest(unittest.TestCase):
    def test_hard_limits_are_the_k54_list(self):
        decisions = read(ROOT / "docs" / "DECISIONS.md")
        k54 = re.search(r"\*\*K-54\..*?yapamayacağım şeylerdir: (.*?)\. Kaynak", decisions, re.S).group(1)
        expected = [item.strip() for item in k54.split(",")]
        section = read(ROOT / "CLAUDE.md").split("## Kesin sınırlar")[1].split("\n\n")[0]
        listed = [ln[2:].strip() for ln in section.splitlines() if ln.startswith("- ")]
        self.assertEqual(listed, expected)

    def test_the_live_folder_rule_and_the_gate_are_named(self):
        text = read(ROOT / "CLAUDE.md")
        for words in (r"C:\Projeler\QuantBIST-yeni", "emir", "surum-kapisi", "on-kayit", "siradaki-is"):
            self.assertIn(words, text)


class SkillFilesTest(unittest.TestCase):
    def test_every_skill_has_a_valid_header(self):
        for name in SKILLS:
            text = read(ROOT / ".claude" / "skills" / name / "SKILL.md")
            head = re.match(r"---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(head, name)
            fields = dict(line.split(":", 1) for line in head.group(1).splitlines())
            self.assertEqual(fields["name"].strip(), name)
            self.assertGreater(len(fields["description"].strip()), 40, name)
            self.assertIn("# ", text[head.end():], name)

    def test_no_skill_touches_the_updater_backup_or_env(self):
        for name in SKILLS:
            text = read(ROOT / ".claude" / "skills" / name / "SKILL.md")
            self.assertNotRegex(text, r"(?i)\.env['\"]?\s*(dosyasını )?(yaz|düzenle|oku)")
            self.assertNotIn("guncelle.py'yi değiştir", text)

    def test_the_robot_points_to_the_rules_instead_of_copying_numbers(self):
        text = read(ROOT / ".claude" / "skills" / "robot" / "SKILL.md")
        for ref in ("CLAUDE.md", "OPERATIONS.md", "surum-kapisi", "siradaki-is", "robot.lock"):
            self.assertIn(ref, text)
        for number in ("09:40", "18:15", "günde en fazla", "≤4", "%98"):
            self.assertNotIn(number, text)

    def test_operations_has_the_gate_section(self):
        text = read(ROOT / "docs" / "OPERATIONS.md")
        self.assertIn("## 5a. Sürüm kapısı ve paketleme", text)
        self.assertIn("günde en fazla 4 kurulum", text)
        self.assertIn("Kuyruk sınırı", text)
        # S127: the owner removed the queue and quota limits on 06.12.2026 (KARARLAR 19, 20); the guide says so and
        # no longer stops on them
        robot = read(ROOT / ".claude" / "skills" / "robot" / "SKILL.md")
        self.assertIn("Kuyruk sınırı kalktı", robot)
        self.assertIn("Kota eşiği kalktı", robot)
        for gone in ("%70", "%60", "aşıldıysa yeni dal açma"):
            self.assertNotIn(gone, robot)


class GateRulesTest(unittest.TestCase):
    def setUp(self):
        self.g = gate()

    def test_the_next_install_skips_the_report_window_and_the_night(self):
        self.assertEqual(self.g.next_install(datetime(2026, 11, 10, 17, 3)), datetime(2026, 11, 10, 17, 40))
        self.assertEqual(self.g.next_install(datetime(2026, 11, 10, 17, 33)), datetime(2026, 11, 10, 20, 40))
        self.assertEqual(self.g.next_install(datetime(2026, 11, 10, 23, 30)), datetime(2026, 11, 11, 7, 40))
        self.assertEqual(self.g.next_install(datetime(2026, 11, 11, 7, 0)), datetime(2026, 11, 11, 7, 40))

    def test_the_window(self):
        ok = self.g.window_ok
        self.assertFalse(ok(datetime(2026, 11, 10, 17, 40), True)[0])  # session
        self.assertFalse(ok(datetime(2026, 11, 10, 18, 40), True)[0])  # report window
        self.assertTrue(ok(datetime(2026, 11, 10, 20, 40), True)[0])
        self.assertTrue(ok(datetime(2026, 11, 11, 7, 40), True)[0])
        self.assertTrue(ok(datetime(2026, 11, 14, 12, 40), False)[0])  # Saturday

    def test_no_package_is_installed_at_23_40(self):
        """S207: KARARLAR 27a (1) and Y8 line 117 keep the 23:40 install closed on every day."""
        for session_day in (True, False):
            self.assertFalse(self.g.window_ok(datetime(2026, 12, 30, 23, 40), session_day)[0])
            self.assertTrue(self.g.window_ok(datetime(2026, 12, 30, 22, 40), session_day)[0])

    def test_a_merge_is_refused_when_a_fast_or_slow_ci_lands_in_a_closed_slot(self):
        ok = self.g.merge_window
        self.assertTrue(ok(datetime(2026, 12, 30, 19, 31), lambda d: True)[0])
        self.assertTrue(ok(datetime(2026, 12, 30, 21, 45), lambda d: True)[0])  # the evening's written limit
        self.assertFalse(ok(datetime(2026, 12, 30, 22, 5), lambda d: True)[0])  # 40 min of CI: 23:40
        self.assertFalse(ok(datetime(2026, 12, 30, 22, 30), lambda d: True)[0])  # 25 min of CI: 23:40
        self.assertFalse(ok(datetime(2026, 12, 30, 23, 18), lambda d: True)[0])  # 20 min of CI: 23:40
        self.assertFalse(ok(datetime(2026, 12, 30, 23, 25), lambda d: True)[0])  # 14 min of CI (15.12.2026): 23:40
        self.assertFalse(ok(datetime(2026, 12, 30, 17, 25), lambda d: True)[0])  # 14 min of CI: 17:40, session
        self.assertFalse(ok(datetime(2026, 12, 30, 21, 55), lambda d: True)[0])  # 46 min of CI: 23:40
        self.assertTrue(ok(datetime(2026, 12, 30, 23, 30), lambda d: True)[0])  # the next morning 07:40
        self.assertFalse(ok(datetime(2026, 12, 30, 8, 10), lambda d: True)[0])  # 40 min of CI: 09:40, session
        self.assertTrue(ok(datetime(2026, 12, 30, 7, 50), lambda d: True)[0])
        self.assertTrue(ok(datetime(2027, 1, 2, 11, 0), lambda d: False)[0])  # Saturday
        self.assertFalse(ok(datetime(2027, 1, 2, 22, 30), lambda d: False)[0])  # Saturday, 23:40

    def test_installs_are_version_changes_on_the_day(self):
        log = ["2026-11-09 20:00:00 | INFO | bot.application | QuantBIST v0.99.107 Telegram bot started (x).",
               "2026-11-10 08:00:00 | INFO | bot.application | QuantBIST v0.99.108 Telegram bot started (x).",
               "2026-11-10 09:00:00 | INFO | bot.application | QuantBIST v0.99.108 Telegram bot started (x).",
               "2026-11-10 13:00:00 | INFO | bot.application | QuantBIST v0.99.111 Telegram bot started (x)."]
        self.assertEqual(self.g.installs_on(log, date(2026, 11, 10)), ["0.99.108", "0.99.111"])

    def test_a_worse_slo_is_named(self):
        before = {"A": ["✅", 1.0], "B": ["⚠️", 0.94], "C": ["✅", None]}
        self.assertEqual(self.g.slo_worse(before, {"A": ("✅", 1.0), "B": ("⚠️", 0.95), "C": ("✅", None)}), [])
        worse = self.g.slo_worse(before, {"A": ("❔", None), "B": ("⚠️", 0.93), "C": ("✅", None)})
        self.assertEqual(len(worse), 2)

    def test_live_health_needs_three_beats_and_no_error(self):
        log = ["2026-11-10 17:44:22,404 | INFO | bot.application | QuantBIST v0.99.113 Telegram bot started (x)."]
        beats = [datetime(2026, 11, 10, 17, 45 + 5 * i) for i in range(3)]
        self.assertTrue(self.g.live_health(log, beats, "0.99.113")[0])
        self.assertFalse(self.g.live_health(log, beats[:2], "0.99.113")[0])
        self.assertFalse(self.g.live_health([*log, "2026-11-10 17:50:00,1 | ERROR | x | boom"], beats, "0.99.113")[0])
        self.assertFalse(self.g.live_health(log, beats, "0.99.114")[0])

    def test_updater_backup_and_record_changes_stay_out_of_a_package(self):
        self.assertEqual(self.g.alone_files(["core/reports/slo.py", "scripts/guncelle.py", "core/backup.py"]),
                         ["scripts/guncelle.py", "core/backup.py"])

    def test_every_alone_file_exists_and_setup_is_caught(self):
        """Öz-denetim 10, Ö55: the list said setup.ps1; the file is scripts/setup.ps1, so it was never caught."""
        self.assertEqual(self.g.alone_files(["scripts/setup.ps1"]), ["scripts/setup.ps1"])
        self.assertEqual([f for f in self.g.ALONE if not (ROOT / f).exists()], [])

    def test_the_gate_never_writes_into_the_live_folder(self):
        text = read(ROOT / "scripts" / "surum_kapisi.py")
        self.assertNotIn("--force", text)
        self.assertNotRegex(text, r"LIVE\s*/[^\n]*\.(write_text|write_bytes|open\()")


if __name__ == "__main__":
    unittest.main()
