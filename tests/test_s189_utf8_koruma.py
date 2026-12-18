"""S189 (4) (koordinatör kuyruğu 7, 17.12.2026): every core command run with `python -m` that prints calls
utf8_output() first.

S189 found research.main printing signs cp1254 lacks into a redirected stdout (UnicodeEncodeError, no report).
research was fixed alone; history.main (the K-134 history comparison) prints an arrow and a warning sign the same
way. On Windows a redirected stdout (a file, a scheduled task) uses cp1254, so such a command dies at its first
line. This guard reads every module under core/ that has an `if __name__ == "__main__"` block and a main(), and
asks that main() call utf8_output() before its first print.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NL = chr(10)
SNIPPET = NL.join([
    "from core.backtest import history",
    "history.compare = lambda path: 'karar ' + chr(0x2192) + ' ' + chr(0x26A0) + chr(0xFE0F)",
    "history.main(['yok.csv'])",
])


def _has_main_guard(tree: ast.Module) -> bool:
    return any(isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.Name)
               and n.test.left.id == "__name__" for n in tree.body)


def _calls(node: ast.AST, name: str) -> list[int]:
    found = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            called = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if called == name:
                found.append(n.lineno)
    return found


def printing_mains_without_utf8() -> list[str]:
    missing = []
    for path in sorted((ROOT / "core").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if not _has_main_guard(tree):
            continue
        mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
        if not mains:
            continue
        prints = _calls(mains[0], "print")
        if not prints:
            continue
        utf8 = _calls(mains[0], "utf8_output")
        if not utf8 or min(utf8) > min(prints):
            missing.append(path.relative_to(ROOT).as_posix())
    return missing


class Utf8GuardTest(unittest.TestCase):
    def test_history_compare_survives_a_cp1254_pipe(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1254")
        env.pop("PYTHONUTF8", None)
        done = subprocess.run([sys.executable, "-c", SNIPPET], cwd=ROOT, env=env, capture_output=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        self.assertIn(chr(0x2192), done.stdout.decode("utf-8"))

    def test_every_printing_core_main_calls_utf8_output_first(self):
        self.assertEqual(printing_mains_without_utf8(), [])

    def test_the_guard_sees_research(self):
        # research.main is the S189 case: the guard must look at it and find it covered
        tree = ast.parse((ROOT / "core" / "backtest" / "research.py").read_text(encoding="utf-8"))
        self.assertTrue(_has_main_guard(tree))
        self.assertNotIn("core/backtest/research.py", printing_mains_without_utf8())


if __name__ == "__main__":
    unittest.main()
