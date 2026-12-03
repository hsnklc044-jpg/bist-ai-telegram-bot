"""
Snapshot of folders that tests must not touch (the real data/, logs/, docs/ and reports/, and on CI the tools folder's cikti/).

A file counts as changed when its size, modification time or content
differs; content is compared by SHA-256 up to HASH_LIMIT bytes, so a
rewrite with the same size and time is still caught. Larger files
(the price store) are compared by size and time only.

Files the running bot writes on its own (heartbeat, log, report runs)
change while the tests run on the user's PC, so outside CI they are
ignored. On CI nothing else runs, and every file counts.

`real_folders()` is the list the whole run is held to (B-020, audit 28.11.2026: the guard used to look at data/ and logs/ only,
and a test that wrote into the tracked docs/, into reports/ or into the robot's cikti/ went unnoticed).
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
from pathlib import Path

HASH_LIMIT = 50_000_000
LIVE_FILES = ("heartbeat.txt", "quantbist.log*", "runs.csv", "daily_*.log", "alerts_sent.json", ".daily.lock",
              "setup_report.txt", "verify_report.txt", "verify_part.txt", "market.db*", "backups")


def real_folders(strict: bool | None = None) -> list[Path]:
    """The real folders a whole test run must leave as it found them.

    data/ and logs/ as always; docs/ (the tracked documents: no test writes there) and reports/ (the real reports go to
    reports/output); and on CI only, the tools folder's cikti/ (what the robot and the release gate write: core.otonom.TOOLS_DIR and
    scripts/surum_kapisi.py's OUT). On the user's PC the robot writes into cikti/ while a run is in progress, so outside CI it is not
    watched, like the bot's own files in data/ and logs/; on CI nothing else runs. The result is read once, when the run starts, and
    used for both snapshots: a test that moves a folder must not move what the guard compares."""

    from core import otonom
    from core.config import paths

    strict = bool(os.environ.get("CI")) if strict is None else strict
    folders = [paths.DATA_DIR, paths.LOG_DIR, paths.ROOT_DIR / "docs", paths.ROOT_DIR / "reports"]
    if strict:
        folders += [Path(otonom.TOOLS_DIR) / "cikti", _gate_output()]
    return list(dict.fromkeys(Path(f) for f in folders))


def _gate_output() -> Path:
    """`OUT` of scripts/surum_kapisi.py (the tests load that file by path, it is not a package)."""

    import importlib.util

    spec = importlib.util.spec_from_file_location("surum_kapisi_write_guard", Path(__file__).resolve().parents[1] / "scripts" / "surum_kapisi.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return Path(gate.OUT)


def violation_message(found: list[str], folders) -> str:
    """What the end of the run says when `changes` is not empty: names every folder it watched, so a docs/ or cikti/ hit does not
    read as a data/ one."""

    names = ", ".join(dict.fromkeys(f"{Path(folder).name}/" for folder in folders))
    return f"\nTests touched a real folder ({names}):\n  " + "\n  ".join(found)


def _live(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts
    return any(fnmatch.fnmatch(part, pattern) for part in parts for pattern in LIVE_FILES)


def _state(path: Path) -> tuple:
    stat = path.stat()
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if stat.st_size <= HASH_LIMIT else ""
    return stat.st_size, stat.st_mtime_ns, digest


def snapshot(folders, strict: bool | None = None) -> dict[str, tuple]:
    strict = bool(os.environ.get("CI")) if strict is None else strict
    state = {}
    for folder in folders:
        folder = Path(folder)
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if path.is_dir() or (not strict and _live(path, folder)):
                continue
            try:
                state[str(path)] = _state(path)
            except OSError:
                continue  # removed while scanning (another process)
    return state


def changes(before: dict[str, tuple], after: dict[str, tuple]) -> list[str]:
    out = [f"oluşturuldu: {p}" for p in sorted(after.keys() - before.keys())]
    out += [f"değişti: {p}" for p in sorted(before.keys() & after.keys()) if before[p] != after[p]]
    out += [f"silindi: {p}" for p in sorted(before.keys() - after.keys())]
    return out
