"""Everything kept safe (L, the user's 11.11.2026 request). Written before the code.

Every night the 21:00 summary says in one line whether every local branch equals its GitHub copy, and in one line
how old the newest copy of the files outside the repository is. The project documents that lived outside the
repository are in docs/ now; scripts with a personal value (the Telegram chat id) never enter the public repository."""

import re
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from core import otonom
from core.market.calendar import ISTANBUL

NOW = datetime(2026, 11, 11, 21, 0, tzinfo=ISTANBUL)


def fake_git(branches: dict[str, tuple[str | None, str | None]], ancestors: set[tuple[str, str]] = frozenset(),
             stderr: str = "", returncode: int = 0):
    """branches: name -> (local sha, origin sha or None); a local sha of None is a branch git did not list"""

    def run(args, **kwargs):
        run.calls += 1
        if args[:2] == ["git", "for-each-ref"]:
            rows = [f"refs/heads/{n} {local}" for n, (local, _) in branches.items() if local]
            rows += [f"refs/remotes/origin/{n} {remote}" for n, (_, remote) in branches.items() if remote]
            return SimpleNamespace(returncode=returncode, stdout="\n".join(rows) + "\n", stderr=stderr)
        if args[:2] == ["git", "merge-base"]:
            return SimpleNamespace(returncode=0 if (args[-2], args[-1]) in ancestors else 1, stdout="", stderr="")
        raise AssertionError(args)

    run.calls = 0
    return run


class BranchesTest(unittest.TestCase):
    def test_all_equal_is_one_short_line(self):
        run = fake_git({"a": ("1", "1"), "b": ("2", "2")})
        self.assertEqual(otonom.branches_line(run=run), "✅ Dallar: 2 yerel dal GitHub'daki kopyasıyla aynı")

    def test_each_kind_of_difference_is_named(self):
        run = fake_git({"a": ("1", "1"), "ileri": ("3", "2"), "yok": ("4", None), "ayri": ("5", "6"),
                        "geride": ("7", "8")},
                       ancestors={("2", "3"), ("7", "8")})
        line = otonom.branches_line(run=run)
        self.assertTrue(line.startswith("⚠️ Dallar: 5 dalın 4'ü farklı"), line)
        for part in ("ileri (gönderilmemiş commit)", "yok (GitHub'da yok)", "ayri (ayrışmış)",
                     "geride (GitHub ileride)"):
            self.assertIn(part, line)

    def test_git_trouble_never_breaks_the_summary(self):
        def broken(*a, **k):
            raise FileNotFoundError("git")

        self.assertIn("kontrol edilemedi", otonom.branches_line(run=broken))

    def test_a_branch_git_cannot_read_is_named_not_a_crash(self):
        # S154: the 05.12.2026 summary said "⚠️ Dallar: kontrol edilemedi (TypeError)" because of one unreadable branch.
        run = fake_git({"a": ("1", "1"), "gone": (None, "9")}, stderr="warning: ignoring broken ref refs/heads/gone\n")
        self.assertEqual(otonom.branches_line(run=run), "⚠️ Dallar: 2 dalın 1'ü farklı: gone (yerelde okunamadı)")

    def test_a_failure_names_the_git_step_it_happened_in(self):
        inner = fake_git({"a": ("1", "2")})
        for step in ("for-each-ref", "merge-base"):
            with self.subTest(step=step):
                def run(args, step=step, **kwargs):
                    if args[1] == step:
                        raise OSError("git")
                    return inner(args, **kwargs)

                self.assertEqual(otonom.branches_line(run=run), f"⚠️ Dallar: kontrol edilemedi (OSError, adım: {step})")

    def test_a_failed_listing_is_never_green(self):
        # S219: git ending with an error listed nothing, and the line said "✅ Dallar: 0 yerel dal ... aynı"
        for run in (fake_git({}, returncode=128), fake_git({"a": ("1", "1")}, returncode=128), fake_git({})):
            line = otonom.branches_line(run=run)
            self.assertTrue(line.startswith("⚠️ Dallar: kontrol edilemedi"), line)

    def test_a_failed_comparison_is_named_and_the_others_are_still_checked(self):
        # audit D-1: one branch whose commit is missing (git 128) must not hide the problems of the others
        inner = fake_git({"a": ("1", "2"), "b": ("3", "4"), "c": ("5", None)}, ancestors={("4", "3")})

        def run(args, **kwargs):
            out = inner(args, **kwargs)
            return SimpleNamespace(returncode=128, stdout="", stderr="fatal") if "1" in args[-2:] else out

        self.assertEqual(otonom.branches_line(run=run),
                         "⚠️ Dallar: 3 dalın 3'ü farklı: b (gönderilmemiş commit), a (karşılaştırılamadı, git 128), c (GitHub'da yok)")

    def test_a_warning_git_gives_is_never_green(self):
        # audit D-2: git leaves a ref with a broken name out of the list, warns and still ends with 0
        run = fake_git({"a": ("1", "1")}, stderr="warning: ignoring ref with broken name refs/heads/dal - Kopya\n")
        self.assertEqual(otonom.branches_line(run=run), "⚠️ Dallar: 2 dalın 1'ü farklı: dal - Kopya (yerelde okunamadı)")
        for text in ("warning: ignoring broken ref refs/remotes/origin/a\n", "warning: something new\n"):
            line = otonom.branches_line(run=fake_git({"a": ("1", "1")}, stderr=text))
            self.assertTrue(line.startswith("⚠️ Dallar: 1 dal okundu, git uyarı verdi"), line)
            line = otonom.branches_line(run=fake_git({"a": ("1", None)}, stderr=text))
            self.assertIn("a (GitHub'da yok)", line)
            self.assertIn("git uyarı verdi", line)

    def test_the_important_differences_come_first(self):
        branches = {f"dal{i:03}": (str(i), None) for i in range(20)} | {"y1": ("a", "b"), "y2": ("c", "d")}
        line = otonom.branches_line(run=fake_git(branches, ancestors={("a", "b"), ("d", "c")}))
        self.assertIn("22'ü farklı: y1 (GitHub ileride), y2 (gönderilmemiş commit), dal000", line)

    def test_one_listing_whatever_the_number_of_branches(self):
        # S219: the check made two git calls for each of 169 branches; on 7 of 30 evenings one call hit its 30 s limit
        run = fake_git({f"b{i}": (str(i), str(i)) for i in range(300)} | {"x": ("a", "b")})
        self.assertIn("301 dalın 1'ü farklı: x (ayrışmış)", otonom.branches_line(run=run))
        self.assertLessEqual(run.calls, 3)

    def test_the_names_are_limited_so_the_summary_still_fits_in_a_message(self):
        run = fake_git({f"dal{i:03}": (str(i), None) for i in range(200)})
        line = otonom.branches_line(run=run)
        self.assertIn("200 dalın 200'ü farklı", line)
        self.assertIn("dal009 (GitHub'da yok)", line)
        self.assertNotIn("dal010", line)
        self.assertTrue(line.endswith("… ve 190 dal daha"), line)

    def test_with_real_git(self):
        import os
        import subprocess
        import tempfile

        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        with tempfile.TemporaryDirectory() as d:
            def git(*args):
                return subprocess.run(["git", *args], cwd=d, env=env, capture_output=True, text=True, encoding="utf-8",
                                      check=True).stdout.strip()

            git("init", "-q")
            tree = git("write-tree")
            one = git("commit-tree", tree, "-m", "one")
            two = git("commit-tree", tree, "-p", one, "-m", "two")
            other = git("commit-tree", tree, "-p", one, "-m", "other")
            for name, local, remote in (("ayni", one, one), ("ileri", two, one), ("geride", one, two), ("ayri", two, other),
                                        ("yok", one, None)):
                git("update-ref", f"refs/heads/{name}", local)
                if remote:
                    git("update-ref", f"refs/remotes/origin/{name}", remote)
            Path(d, ".git", "refs", "heads", "bozuk").write_text("not a sha\n", encoding="ascii")
            Path(d, ".git", "refs", "heads", "dal - Kopya").write_text(one + "\n", encoding="ascii")
            Path(d, ".git", "refs", "remotes", "origin", "eksik").write_text("1" * 40 + "\n", encoding="ascii")
            git("update-ref", "refs/heads/eksik", one)
            line = otonom.branches_line(repo=Path(d))
        self.assertTrue(line.startswith("⚠️ Dallar: 8 dalın 7'ü farklı: "), line)
        for part in ("ileri (gönderilmemiş commit)", "geride (GitHub ileride)", "ayri (ayrışmış)", "yok (GitHub'da yok)",
                     "bozuk (yerelde okunamadı)", "dal - Kopya (yerelde okunamadı)", "eksik ("):
            self.assertIn(part, line)
        self.assertNotIn("ayni", line)

    def test_it_only_reads(self):
        import inspect

        source = inspect.getsource(otonom.branches_line)
        for command in ('"push"', '"fetch"', '"checkout"', '"reset"', '"branch"', '"commit"', '"pull"'):
            self.assertNotIn(command, source)  # only for-each-ref and merge-base


class OutsideCopyTest(unittest.TestCase):
    def test_the_newest_copy_and_its_age(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(otonom.outside_copy_line(Path(d), NOW),
                             "⚠️ Depo dışı dosyalar: yedekte kopyası yok")
            old = Path(d, "quantbist_depo_disi_2026-11-01.zip")
            new = Path(d, "quantbist_depo_disi_2026-11-11.zip")
            for p in (old, new):
                p.write_bytes(b"x")
            os.utime(new, (NOW.timestamp(), (NOW - timedelta(days=0, hours=20)).timestamp()))
            os.utime(old, (NOW.timestamp(), (NOW - timedelta(days=10)).timestamp()))
            self.assertEqual(otonom.outside_copy_line(Path(d), NOW),
                             "✅ Depo dışı dosyalar: son kopya 11.11 (0 gün önce)")
            os.utime(new, (NOW.timestamp(), (NOW - timedelta(days=9)).timestamp()))
            self.assertIn("⚠️ Depo dışı dosyalar: son kopya", otonom.outside_copy_line(Path(d), NOW))

    def test_the_summary_carries_both_lines(self):
        text = otonom.summary_text(NOW, [], "", [], {"next": "x"}, checks=["✅ Dallar: 1", "✅ Depo dışı: 1"])
        lines = text.splitlines()
        self.assertIn("✅ Dallar: 1", lines)
        self.assertLess(lines.index("✅ Depo dışı: 1"), lines.index("Yarın sıradaki iş: x"))
        import inspect

        source = inspect.getsource(otonom.build_summary)
        self.assertIn("branches_line(", source)
        self.assertIn("outside_copy_line(", source)


class MovedDocsTest(unittest.TestCase):
    MOVED = ("docs/MODEL_6_12_AY.md", "docs/KARNE_KURALI.md", "docs/OTONOM_KURALLAR.md", "docs/OTONOM_GOREV.md",
             "docs/GOZLEMLER.md")

    def test_the_project_documents_are_in_the_repository(self):
        for path in self.MOVED:
            self.assertTrue(Path(path).exists(), path)

    def test_the_private_repository_and_personal_values_stay_out(self):
        chat = re.compile(r"\b1\d{9}\b")
        for path in (*self.MOVED, "scripts/araclar/fiyat_cevir.py"):
            text = Path(path).read_text(encoding="utf-8")
            self.assertNotIn("hsnklc044-jpg-bist-ai-bot", text, path)
            self.assertIsNone(chat.search(text), path)

    def test_the_skills_read_the_rules_from_the_repository(self):
        for skill in (".claude/skills/robot/SKILL.md", ".claude/skills/siradaki-is/SKILL.md"):
            text = Path(skill).read_text(encoding="utf-8")
            self.assertIn("docs/OTONOM_KURALLAR.md", text)
            self.assertNotIn(r"QuantBIST-araclar\otonom_kurallar.md", text)

    def test_the_one_off_scripts_with_the_chat_id_are_not_here(self):
        self.assertFalse(Path("scripts/araclar/tarama_ekle.py").exists())
        self.assertFalse(Path("scripts/araclar/tarama_ekle2.py").exists())

    def test_the_converter_writes_outside_the_repository_by_default(self):
        source = Path("scripts/araclar/fiyat_cevir.py").read_text(encoding="utf-8")
        self.assertIn("--klasor", source)


if __name__ == "__main__":
    unittest.main()
