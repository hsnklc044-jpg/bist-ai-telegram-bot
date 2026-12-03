"""Experiment registry and trial counter (QB-ARS-1 §6, S-1; Faz A, 18.11.2026).

Layout under ``data/deneyler/``::

    <deney>/kayit.json          written once at registration (pre-registration, code, data digest, params)
    <deney>/sonuc_0001.json     one file per run, never overwritten
    deneme_sayaci.csv           append-only: every run adds one line; there is no reset
    butunluk.csv                append-only, hash-chained: one row per file written here (KT-03)

Records are never changed or deleted (ANAYASA Md. 11). ``verify`` reports changed, missing, stray or
counter-mismatched files and a broken chain; ``head`` gives the chain's last hash, which the daily
KT-03 check keeps outside this folder, so that cutting the tail of every file at once is caught too.
Plain JSON and CSV only (Md. 14).

Red team (18.11.2026 night) hardened: the chain and outside head, stray files, per-experiment counter
check, lowercase names without Windows device names, serialisation before the file is opened.

Re-measurements (K-133 (5); S103, merkez 03.12.2026): an experiment registered with ``remeasurement="K-134"``
(one of REMEASUREMENTS, the decisions K-134 to K-139) re-measures registered rules and is not a new trial. Its
kayit.json says ``"yeniden_olcum": "K-134"`` (in the chain, so the mark cannot be added or dropped unseen) and its
runs are counted by ``remeasurement_count``, never by ``trial_count``. The mark is not a bare declaration (second
eye on b1ee9b5, A1 residual): registering with any other mark is refused, and a record whose mark is not on the
list (``true``, another K number) counts as a trial. ``when`` fixes the timestamps, so the same input writes
the same bytes: the registered-trials list (core.research.kayitli_denemeler) builds the registry that way and
stores its head outside this folder, in the repository.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import stat
from datetime import datetime
from pathlib import Path

from core.config.paths import DATA_DIR
from core.market.calendar import ISTANBUL

ROOT = DATA_DIR / "deneyler"
# The live install (scripts/surum_kapisi.py). No registry is written in it, under it or through a link into it (second
# eye on c91bd5c): register and record_result refuse such a root (LiveFolderError) before anything is read or written.
LIVE = Path(r"C:\Projeler\QuantBIST-yeni")
# K-133 (5): the only decisions whose measurements re-measure registered rules (second eye on b1ee9b5, item 10). A
# re-measurement mark must name one of them; any other run is a trial and counts toward N.
REMEASUREMENTS = ("K-134", "K-135", "K-136", "K-137", "K-138", "K-139")
COUNTER = "deneme_sayaci.csv"
MANIFEST = "butunluk.csv"
RECORD = "kayit.json"
NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
DEVICES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)), *(f"lpt{i}" for i in range(10))}
GENESIS = "0" * 64
RESULT = re.compile(r"^sonuc_(\d{4})\.json$")


class RecordExistsError(FileExistsError):
    """An experiment or result is written once; a second write is refused."""


class LiveFolderError(ValueError):
    """The registry's folder is the live install, is under it, or is reached through a link into it."""


def _is_link(path: Path) -> bool:
    """A symbolic link, or a Windows junction (a mount-point reparse point; Path.is_junction is Python 3.12+)."""

    if path.is_symlink():
        return True
    try:
        tag = getattr(os.lstat(path), "st_reparse_tag", 0)
    except OSError:
        return False
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def live_folder(root: Path | str, live: Path | str | None = None) -> str | None:
    """Why no registry may be written at `root`: `root` is the live install (`live`, default LIVE) or a folder under
    it, or `root`, its data folder or a folder above them is a junction or symbolic link that resolves into it. None
    otherwise. Nothing is written."""

    live_path = Path(os.path.abspath(live or LIVE))
    live_real = live_path.resolve()
    root = Path(os.path.abspath(root))
    for folder in (root, *root.parents):
        if not os.path.lexists(folder) or not _is_link(folder):
            continue
        real = folder.resolve()
        if real == live_real or live_real in real.parents:
            return f"{folder} canlı kuruluma bağlı ({real})"
    real = root.resolve()
    for inside, top in ((root, live_path), (real, live_real)):
        if inside == top or top in inside.parents:
            return f"{root} canlı kurulumun içinde ({live_path})"
    return None


def _refuse_live(root: Path) -> None:
    why = live_folder(root)
    if why:
        raise LiveFolderError(f"deney kaydına yazılmadı: {why}. Kayıt ölçüm çalışma kopyasının kendi data klasöründe "
                              "tutulur; canlı klasöre hiçbir şey yazılmadı.")


def _now() -> datetime:
    return datetime.now(ISTANBUL)


def _check_name(name: str) -> str:
    if not isinstance(name, str) or not NAME.match(name) or ".." in name or name.split(".")[0] in DEVICES:
        raise ValueError(f"geçersiz deney adı (küçük harf, rakam, . _ -; aygıt adı olamaz): {name!r}")
    return name


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _row_hash(prev: str, path: str, sha: str, when: str) -> str:
    return hashlib.sha256(f"{prev}|{path}|{sha}|{when}".encode()).hexdigest()


def _manifest(root: Path) -> list[dict]:
    path = root / MANIFEST
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _append_manifest(root: Path, rel: str, sha: str, now: datetime | None = None) -> None:
    rows = _manifest(root)
    prev = rows[-1]["satir"] if rows else GENESIS
    when = (now or _now()).isoformat()
    path = root / MANIFEST
    new = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["yol", "sha256", "zaman", "onceki", "satir"])
        w.writerow([rel, sha, when, prev, _row_hash(prev, rel, sha, when)])


def _append_counter(root: Path, name: str, n: int, now: datetime | None = None) -> None:
    path = root / COUNTER
    new = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["zaman", "deney", "n"])
        w.writerow([(now or _now()).isoformat(), name, str(n)])


def _write_once(path: Path, data: dict, root: Path, now: datetime | None = None) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"  # fails first
    try:
        with open(path, "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except FileExistsError as exc:
        raise RecordExistsError(str(path)) from exc
    _append_manifest(root, path.relative_to(root).as_posix(), _sha(path), now)


def register(name: str, preregistration: dict, code_version: str, data_digest: str, params: dict,
             root: Path = ROOT, *, remeasurement: str | None = None, when: datetime | None = None) -> Path:
    """Create the experiment folder with its record. Refuses a second registration of the same name.
    `remeasurement`: the decision (one of REMEASUREMENTS, K-134 to K-139) whose measurement re-measures registered
    rules (K-133 (5)); its runs never count as trials. Any other value is refused (ValueError) before anything is
    written. `when`: the timestamp to write instead of now (a deterministic registry, kayitli_denemeler). A `root` in
    the live install or linked into it (live_folder) is refused first (LiveFolderError)."""

    _refuse_live(root)
    folder = root / _check_name(name)
    record = {"deney": name, "on_kayit": preregistration, "kod_surumu": code_version, "veri_ozeti": data_digest,
              "parametreler": params, "kayit_zamani": (when or _now()).isoformat()}
    if remeasurement is not None:  # only then: a record without the key reads as a trial, as every record before S103
        if remeasurement not in REMEASUREMENTS:
            raise ValueError(f"yeniden ölçüm işareti yalnız {', '.join(REMEASUREMENTS)} olabilir, "
                             f"{remeasurement!r} değil; öteki çalışmalar deneme sayılır (K-133 (5))")
        record["yeniden_olcum"] = remeasurement
    json.dumps(record, allow_nan=False)  # refuse unstorable input before anything is created
    root.mkdir(parents=True, exist_ok=True)
    if folder.exists():
        raise RecordExistsError(str(folder))
    folder.mkdir()
    _write_once(folder / RECORD, record, root, when)
    return folder


def _rows(root: Path) -> list[dict]:
    path = root / COUNTER
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def is_remeasurement(name: str, root: Path = ROOT) -> bool:
    """True when the experiment's record says it re-measures registered rules for one of REMEASUREMENTS (K-133 (5)).
    A record that cannot be read, or whose mark is not on the list (``true``, another K number), counts as a trial:
    its runs then raise the count, never lower it (verify reports an unreadable record)."""

    try:
        record = json.loads((root / name / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(record, dict):
        return False
    mark = record.get("yeniden_olcum")
    return isinstance(mark, str) and mark in REMEASUREMENTS


def _runs(root: Path, name: str | None, remeasured: bool) -> int:
    marks: dict[str, bool] = {}
    count = 0
    for r in _rows(root):
        if name is not None and r["deney"] != name:
            continue
        if r["deney"] not in marks:
            marks[r["deney"]] = is_remeasurement(r["deney"], root)
        count += marks[r["deney"]] == remeasured
    return count


def trial_count(name: str | None = None, root: Path = ROOT) -> int:
    """How many trials were recorded (all experiments, or one): every run, except the runs of an experiment
    registered as a re-measurement (K-133 (5): they do not raise N)."""

    return _runs(root, name, remeasured=False)


def remeasurement_count(name: str | None = None, root: Path = ROOT) -> int:
    """How many runs re-measured registered rules (all experiments, or one); never part of trial_count."""

    return _runs(root, name, remeasured=True)


def trial_counts(root: Path = ROOT) -> dict[str, int]:
    """trial_count per experiment, for the experiments with at least one trial (re-measurements left out)."""

    names = dict.fromkeys(r["deney"] for r in _rows(root))
    counts = {name: trial_count(name, root) for name in names}
    return {name: n for name, n in counts.items() if n}


def record_result(name: str, result: dict, root: Path = ROOT, *, when: datetime | None = None) -> int:
    """Store one run's result and count it; returns this experiment's run number (1, 2, ...).
    `when`: the timestamp to write instead of now (a deterministic registry, kayitli_denemeler). A `root` in the live
    install or linked into it (live_folder) is refused first (LiveFolderError), before anything is read there."""

    _refuse_live(root)
    folder = root / _check_name(name)
    if not (folder / RECORD).exists():
        raise FileNotFoundError(f"kayıtlı deney yok: {name}")
    n = sum(1 for r in _rows(root) if r["deney"] == name) + 1  # every run of it, re-measurement or not
    _write_once(folder / f"sonuc_{n:04d}.json", {"deney": name, "n": n, "sonuc": result,
                                                 "zaman": (when or _now()).isoformat()}, root, when)
    _append_counter(root, name, n, when)
    return n


def head(root: Path = ROOT) -> str:
    """'<rows>:<last row hash>' of the integrity chain; kept outside this folder by the KT-03 check."""

    rows = _manifest(root)
    return f"{len(rows)}:{rows[-1]['satir'] if rows else GENESIS}"


def verify(root: Path = ROOT, expected_head: str | None = None) -> list[str]:
    """KT-03: chain intact, every listed file unchanged, no stray file, counter consistent per experiment,
    and (if given) the chain still contains the head recorded earlier outside this folder."""

    problems: list[str] = []
    if not root.exists():
        return ["kök klasör yok"] if expected_head and not expected_head.startswith("0:") else []
    entries = _manifest(root)
    on_disk = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} - {MANIFEST, COUNTER}
    if not entries and (on_disk or (root / COUNTER).exists()):
        problems.append(f"{MANIFEST} eksik ama kayıt dosyaları var")
    prev = GENESIS
    listed: set[str] = set()
    results: dict[str, set[int]] = {}
    for i, e in enumerate(entries):
        if e.get("onceki") != prev or e.get("satir") != _row_hash(prev, e["yol"], e["sha256"], e["zaman"]):
            problems.append(f"{MANIFEST}: zincir {i + 1}. satırda kırık")
        prev = e.get("satir", "")
        listed.add(e["yol"])
        path = root / e["yol"]
        if not path.exists():
            problems.append(f"eksik: {e['yol']}")
        elif _sha(path) != e["sha256"]:
            problems.append(f"değişti: {e['yol']}")
        parts = e["yol"].split("/")
        m = RESULT.match(parts[-1]) if len(parts) == 2 else None
        if m:
            results.setdefault(parts[0], set()).add(int(m.group(1)))
    for stray in sorted(on_disk - listed):
        problems.append(f"kayıtsız dosya: {stray}")
    counted: dict[str, list[int]] = {}
    for r in _rows(root):
        counted.setdefault(r["deney"], []).append(int(r["n"]))
    for name in sorted(set(results) | set(counted)):
        got, want = counted.get(name, []), sorted(results.get(name, set()))
        if got != list(range(1, len(got) + 1)) or got != want:
            problems.append(f"{COUNTER}: {name} sayaç {got}, sonuç dosyaları {want}")
    if expected_head:
        n, _, h = expected_head.partition(":")
        if len(entries) < int(n) or (int(n) and entries[int(n) - 1].get("satir") != h):
            problems.append(f"{MANIFEST}: dışarıda saklanan baş ({expected_head[:16]}…) zincirde yok; kuyruk kesilmiş")
    return problems


def summary_line(root: Path = ROOT, now: datetime | None = None) -> str:
    """The monthly report line (QB-ARS-1 §6). Validation status is added by the report, not here. Runs of a
    re-measurement are named apart (K-133 (5))."""

    now = now or _now()
    month = f"{now:%Y-%m}"
    marks: dict[str, bool] = {}
    runs = remeasured = 0
    for r in _rows(root):
        if r["zaman"].startswith(month):
            marked = marks.setdefault(r["deney"], is_remeasurement(r["deney"], root))
            remeasured += marked
            runs += not marked
    experiments = sum(1 for p in root.glob(f"*/{RECORD}")) if root.exists() else 0
    return f"Bu ay {runs} deneme" + (f", {remeasured} yeniden ölçüm" if remeasured else "") + \
        f", {experiments} deney kayıtlı."
