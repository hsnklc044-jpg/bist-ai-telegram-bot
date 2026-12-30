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


# Independent audit 23.12.2026: output can come before the first print (argparse --help, a helper that prints,
# sys.stdout.write), so the rule is stricter: in a module that writes output, utf8_output is the FIRST call main makes.
OUTPUT_CALLS = {"print", "parse_args", "print_help", "print_usage"}
EXTRA = ("scripts/bildir.py",)  # outside core/, prints the message before sending it (audit 23.12)


def _called(call: ast.Call) -> str | None:
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def _writes_output(tree: ast.Module) -> bool:
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            if _called(n) in OUTPUT_CALLS:
                return True
            f = n.func  # sys.stdout.write(...)
            if (isinstance(f, ast.Attribute) and f.attr == "write" and isinstance(f.value, ast.Attribute)
                    and f.value.attr == "stdout"):
                return True
    return False


def _utf8_names(tree: ast.Module) -> set[str]:
    names = {"utf8_output"}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            names |= {a.asname for a in n.names if a.name == "utf8_output" and a.asname}
    return names


def _first_call(func: ast.AST) -> ast.Call | None:
    """The first call main makes, in source order; calls inside nested functions or lambdas do not run yet."""

    calls, todo = [], list(ast.iter_child_nodes(func))
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            continue
        if isinstance(n, ast.Call):
            calls.append(n)
        todo.extend(ast.iter_child_nodes(n))
    return min(calls, key=lambda c: (c.lineno, c.col_offset)) if calls else None  # f()(x): same place, no name


def _on_stdout(call: ast.Call) -> bool:
    """utf8_output() or utf8_output(sys.stdout). Independent audit 23.12 (T1): with another stream, sys.stderr say,
    stdout keeps cp1254 and the command dies as before."""

    given = [*call.args, *(k.value for k in call.keywords)]
    return not given or (len(given) == 1 and isinstance(given[0], ast.Attribute) and given[0].attr == "stdout")


def needs_utf8_first(source: str) -> bool | None:
    """None: not a command (no __main__ block or no main); False: covered or writes nothing; True: missing."""

    tree = ast.parse(source)
    mains = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "main"]
    if not _has_main_guard(tree) or not mains:
        return None
    if not _writes_output(tree):
        return False
    first = _first_call(mains[0])
    return first is None or _called(first) not in _utf8_names(tree) or not _on_stdout(first)


# the 14 commands S189 (4) changed: a guard that no longer looks at one of these folders is red (audit 23.12, T2)
CHANGED = {f"core/{name}.py" for name in (
    "backtest/candidates", "backtest/diagnose", "backtest/expectations", "backtest/history", "backtest/reliability",
    "backtest/run", "backtest/scenarios", "market/calendar", "market/crosscheck", "market/membership",
    "market/quality", "reports/verify", "research/tahmin_defteri")} | set(EXTRA)


def _commands() -> list[Path]:
    return sorted((ROOT / "core").rglob("*.py")) + [ROOT / rel for rel in EXTRA]


def printing_mains_without_utf8() -> list[str]:
    return [path.relative_to(ROOT).as_posix() for path in _commands()
            if needs_utf8_first(path.read_text(encoding="utf-8"))]


def examined_commands() -> list[str]:
    return [path.relative_to(ROOT).as_posix() for path in _commands()
            if needs_utf8_first(path.read_text(encoding="utf-8")) is not None]


def _module(body: str) -> str:
    return body + NL + "if __name__ == '__main__':" + NL + "    main()" + NL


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
        self.assertIn("core/backtest/research.py", examined_commands())
        self.assertNotIn("core/backtest/research.py", printing_mains_without_utf8())

    def test_the_guard_examines_every_command(self):
        # positive control (audit 23.12): the guard really looks at the commands, bildir.py included
        self.assertEqual(len(CHANGED), 14)
        self.assertEqual(sorted(CHANGED - set(examined_commands())), [])

    def test_the_guard_catches_output_before_utf8_output(self):
        imp = "    from core.infrastructure.console import utf8_output" + NL
        cases = {
            "print first": "def main():" + NL + "    print('x')" + NL + imp + "    utf8_output()",
            "argparse first": ("import argparse" + NL + "def main(argv=None):" + NL
                               + "    args = argparse.ArgumentParser().parse_args(argv)" + NL + imp + "    utf8_output()"),
            "helper first": ("def _banner():" + NL + "    print('x')" + NL + "def main():" + NL + "    _banner()" + NL
                             + imp + "    utf8_output()"),
            "stdout.write first": ("import sys" + NL + "def main():" + NL + "    sys.stdout.write('x')" + NL + imp
                                   + "    utf8_output()"),
            "never": "def main():" + NL + "    print('x')",
            "another stream": "import sys" + NL + "def main():" + NL + imp + "    utf8_output(sys.stderr)" + NL + "    print('x')",
            "another stream by name": ("import sys" + NL + "def main():" + NL + imp + "    utf8_output(stream=sys.stderr)"
                                       + NL + "    print('x')"),
        }
        for name, body in cases.items():
            with self.subTest(name):
                self.assertTrue(needs_utf8_first(_module(body)))

    def test_the_guard_accepts_utf8_output_first(self):
        aliased = ("from core.infrastructure.console import utf8_output as u8" + NL + "def main():" + NL + "    u8()"
                   + NL + "    print('x')")
        plain = ("def main():" + NL + "    from core.infrastructure.console import utf8_output" + NL
                 + "    utf8_output()  # first" + NL + "    print('x' + str(len('y')))")
        named = ("import sys" + NL + "from core.infrastructure.console import utf8_output" + NL + "def main():" + NL
                 + "    utf8_output(sys.stdout)" + NL + "    print('x')")
        silent = "def main():" + NL + "    return 0"
        self.assertFalse(needs_utf8_first(_module(aliased)))
        self.assertFalse(needs_utf8_first(_module(plain)))
        self.assertFalse(needs_utf8_first(_module(named)))
        self.assertFalse(needs_utf8_first(_module(silent)))
        self.assertIsNone(needs_utf8_first("def main():" + NL + "    print('x')" + NL))


if __name__ == "__main__":
    unittest.main()
