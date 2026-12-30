"""
The lock file must pin every direct dependency, and the running
interpreter must be the supported version.
"""

import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _names(path: Path) -> set[str]:
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-r"):
            continue
        names.add(re.split(r"[<>=!~\[ ;]", line, maxsplit=1)[0].lower().replace("_", "-"))
    return names


class EnvironmentTest(unittest.TestCase):
    def test_lock_pins_every_dependency(self):
        lock = ROOT / "requirements.lock"
        pinned = {}
        for line in lock.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                self.assertIn("==", line, f"not pinned: {line}")
                name, version = line.split("==", 1)
                pinned[name.lower().replace("_", "-")] = version

        wanted = _names(ROOT / "requirements.txt") | _names(ROOT / "requirements-dev.txt")
        self.assertEqual(wanted - set(pinned), set(), "missing from requirements.lock")

    def test_supported_python(self):
        self.assertGreaterEqual(sys.version_info[:2], (3, 11))


class VersionTest(unittest.TestCase):
    def test_package_version_matches_pyproject(self):
        import tomllib

        from core import __version__

        meta = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(__version__, meta["project"]["version"])


if __name__ == "__main__":
    unittest.main()


class LocalWorkFoldersTest(unittest.TestCase):
    """The user keeps backups/, qb/ and research_workspace/ in the live folder (not in the repo).
    setup.ps1/verify.ps1 run `ruff check .` there: those folders must not fail the check."""

    def test_ruff_skips_local_work_folders(self):
        import shutil
        import subprocess
        import tempfile

        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(root / "pyproject.toml", tmp)
            for folder in ("backups", "qb", "research_workspace/ohlc_audit"):
                (Path(tmp) / folder).mkdir(parents=True)
                (Path(tmp) / folder / "x.py").write_text("from pathlib import Path\nimport os\nimport json\n",
                                                         encoding="utf-8")  # unsorted, unused
            result = subprocess.run([sys.executable, "-m", "ruff", "check", "."], cwd=tmp,
                                    capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


@unittest.skipUnless(importlib.util.find_spec("ruff"), "ruff is not installed")
class RuffCoverageTest(unittest.TestCase):
    """S123: `extend-exclude = ["reports", ...]` matched every folder of that name, so core/reports/ (slo.py,
    health.py, daily.py) was never linted, here or on CI, while `ruff check .` said "All checks passed!"."""

    def linted(self, root: Path) -> set[str]:
        """The Python files `ruff check .` looks at in `root`, relative to it."""

        result = subprocess.run([sys.executable, "-m", "ruff", "check", ".", "--show-files", "--no-cache"], cwd=root,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        files = [Path(line.strip()).resolve() for line in result.stdout.splitlines() if line.strip()]
        return {f.relative_to(root.resolve()).as_posix() for f in files if f.suffix == ".py"}

    def test_every_python_file_of_the_code_folders_is_linted(self):
        wanted = {p.relative_to(ROOT).as_posix() for folder in ("core", "bot", "scripts", "tests")
                  for p in (ROOT / folder).rglob("*.py")}
        self.assertIn("core/reports/slo.py", wanted)
        self.assertEqual(sorted(wanted - self.linted(ROOT)), [])

    def test_only_the_root_folders_are_skipped(self):
        skipped = ("reports", "logs", "data", "backups", "qb", "research_workspace")
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(ROOT / "pyproject.toml", tmp)
            for folder in (*skipped, *(f"{name}/alt" for name in skipped), *(f"core/{name}" for name in skipped)):
                (Path(tmp) / folder).mkdir(parents=True, exist_ok=True)
                (Path(tmp) / folder / "x.py").write_text("x = 1\n", encoding="utf-8")
            self.assertEqual(self.linted(Path(tmp)), {f"core/{name}/x.py" for name in skipped})


class SetupScriptTest(unittest.TestCase):
    """DR drill 27.10 (run 40513818221): on a zip install (no .git) Windows PowerShell 5.1 turned
    git's stderr into a terminating error under ErrorActionPreference=Stop and setup.ps1 stopped."""

    def test_native_stderr_never_stops_setup(self):
        text = (ROOT / "scripts" / "setup.ps1").read_text(encoding="utf-8")
        first_redirect = min(text.index(m) for m in ("2>$null", "2>&1") if m in text)
        relaxed = text.find('$ErrorActionPreference = "Continue"')
        self.assertNotEqual(relaxed, -1, "native commands must run under Continue")
        self.assertLess(relaxed, first_redirect)

    def test_install_failures_still_stop(self):
        text = (ROOT / "scripts" / "setup.ps1").read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("if ($LASTEXITCODE -ne 0)"), 3)  # venv, pip, packages
