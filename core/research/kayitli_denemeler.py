"""Registered trials: DSR's N for Group B (K-93 (4), K-133 (5), K-137; S103 and the S93 second eye, merkez 03.12.2026).

docs/KAYITLI_DENEMELER.md lists the registered real trials (14: the 6 main-table rules, Aşama 3's 3 hypotheses and
the 5 live views of K-93 (1)), the list's date and the head digest the registry built from it must contain. It also
says, in one line, why RESEARCH_LOG counts 13 rules and K-93 (4) 14 trials. KAYITLI_N pins the count: a list of any
other length is refused, so N does not change without a code change next to a DECISIONS record.

    python -m core.research.kayitli_denemeler denetle   # N, or why there is none (read-only)
    python -m core.research.kayitli_denemeler kur       # builds data/deneyler from the list where there is none
    python -m core.research.kayitli_denemeler bas       # the head the list builds (for the list's stored line)

`kur` is run once, at measurement time (the first step of the Group B measurement on the PC that measures, after
the branch is installed through the gate); the installer does not run it. It writes only where there is no
registry: every listed trial as one experiment with one counted run and no result figure, with the list's date as
every timestamp, so the same list gives the same bytes and the same head on every PC. It builds into a side folder
and renames that into place only when its head equals the stored one; otherwise nothing is left behind.

Where (second eye on b1ee9b5, merkez 03.12.2026, item 4): the registry is the measurement working copy's own
data/deneyler, next to its code (experiments.ROOT). `kur` stops with a message and writes nothing when that folder,
its data folder or a folder above them is a junction or symbolic link that resolves into the live install (LIVE):
a working copy whose data folder is linked to the live one would otherwise build the registry there.

registered_n() is what the research report's corrected DSR line uses (research.registered_trials): N = KAYITLI_N
only when the registry contains the stored head (a tail cut from every file at once is caught) and its counted
trials are exactly the listed ones, one run each (an unlisted trial or an unmarked second run is caught; a
re-measurement, experiments.register(remeasurement=<one of experiments.REMEASUREMENTS, K-134 to K-139>), is not a
trial; any other mark counts as one). Otherwise (None, why): no N rather than a wrong one. Reading never creates the
registry.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import tempfile
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path

from core.market.calendar import ISTANBUL
from core.research import experiments

REPO = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\Projeler\QuantBIST-yeni")  # the live install (scripts/surum_kapisi.py): `kur` never builds there
LIST_FILE = REPO / "docs" / "KAYITLI_DENEMELER.md"
LIST_NAME = "docs/KAYITLI_DENEMELER.md"
# K-93 (4), K-133 (5): Group B's registered trials. Changes only with a DECISIONS record written before a measurement,
# in the same commit as the list and its stored head (K-137: N is never chosen after a result is seen).
KAYITLI_N = 14
SETUP = "python -m core.research.kayitli_denemeler kur"
_ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|\s*$")
_DATE = re.compile(r"^Liste tarihi: (\d{4}-\d{2}-\d{2})\s*$", re.M)
_HEAD = re.compile(r"Beklenen baş özeti: `(\d+:[0-9a-f]{64})`")
_COLUMNS = ("deney", "kural", "grup", "tarih", "kaynak")
_RESULT = "kayıtlı deneme, N'ye sayılır (K-93 (4)); sonucu kaynağında, burada sayı yok"


@dataclass(frozen=True)
class Trial:
    no: int
    name: str
    rule: str
    group: str
    day: date
    source: str


@dataclass(frozen=True)
class Listed:
    trials: tuple[Trial, ...]
    day: date
    head: str

    @property
    def when(self) -> datetime:
        """Every timestamp the registry built from the list carries: the list's date, not the time of building."""

        return datetime.combine(self.day, time(0, 0), tzinfo=ISTANBUL)


def read(path: Path | str | None = None) -> Listed:
    """The list, checked: rows numbered 1..KAYITLI_N without a gap, valid and distinct registry names, ISO dates, no
    empty cell, the list's date and the stored head. ValueError otherwise."""

    path = Path(path or LIST_FILE)
    text = path.read_text(encoding="utf-8")
    trials = []
    for line in text.splitlines():
        match = _ROW.match(line)
        if not match:
            continue
        cells = [cell.strip() for cell in match.group(2).split("|")]
        if len(cells) != len(_COLUMNS) or not all(cells):
            raise ValueError(f"{path.name}: {match.group(1)}. satırda {len(_COLUMNS)} dolu sütun olmalı "
                             f"({', '.join(_COLUMNS)})")
        name, rule, group, day, source = cells
        trials.append(Trial(int(match.group(1)), experiments._check_name(name), rule, group, date.fromisoformat(day),
                            source))
    if [t.no for t in trials] != list(range(1, len(trials) + 1)):
        raise ValueError(f"{path.name}: sıra numaraları 1'den aralıksız artmalı")
    if len({t.name for t in trials}) != len(trials):
        raise ValueError(f"{path.name}: bir deney adı iki kez yazılmış")
    if len(trials) != KAYITLI_N:
        raise ValueError(f"{path.name}: {len(trials)} kayıtlı deneme; K-93 (4) ve K-133 (5) {KAYITLI_N} der")
    day, head = _DATE.search(text), _HEAD.search(text)
    if not day or not head:
        raise ValueError(f"{path.name}: 'Liste tarihi' ya da 'Beklenen baş özeti' satırı yok")
    return Listed(tuple(trials), date.fromisoformat(day.group(1)), head.group(1))


def _build(root: Path, listed: Listed) -> None:
    for trial in listed.trials:
        record = {"liste": LIST_NAME, "sira": trial.no, "kural": trial.rule, "grup": trial.group,
                  "tarih": trial.day.isoformat(), "kaynak": trial.source}
        experiments.register(trial.name, record, "bilinmiyor", "bilinmiyor", {}, root=root, when=listed.when)
        experiments.record_result(trial.name, {"not": _RESULT, "kaynak": trial.source}, root=root, when=listed.when)


def head_of(listed: Listed) -> str:
    """The head of the registry the list builds, worked out in a temporary folder (nothing else is written)."""

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "deneyler"
        _build(root, listed)
        return experiments.head(root)


class LiveFolderError(ValueError):
    """The registry's folder, its data folder or a folder above them is a link into the live install."""


def _is_link(path: Path) -> bool:
    """A symbolic link, or a Windows junction (a mount-point reparse point; Path.is_junction is Python 3.12+)."""

    if path.is_symlink():
        return True
    try:
        tag = getattr(os.lstat(path), "st_reparse_tag", 0)
    except OSError:
        return False
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def live_link(root: Path | str, live: Path | str | None = None) -> str | None:
    """Why the registry may not be built at `root`: `root`, its data folder or a folder above them is a junction or
    symbolic link that resolves into the live install (`live`, default LIVE). None when there is no such link."""

    live_real = Path(live or LIVE).resolve()
    root = Path(os.path.abspath(root))
    for folder in (root, *root.parents):
        if not os.path.lexists(folder) or not _is_link(folder):
            continue
        real = folder.resolve()
        if real == live_real or live_real in real.parents:
            return f"{folder} canlı kuruluma bağlı ({real})"
    return None


def install(root: Path | str | None = None, path: Path | str | None = None, live: Path | str | None = None) -> str:
    """Build the registry from the list where there is none; returns its head. An existing registry is never written
    to (RecordExistsError). The registry is built in a side folder next to `root` and renamed into place only when its
    head is the list's stored head (ValueError otherwise, nothing left behind). A `root` linked into the live install
    (live_link) is refused first (LiveFolderError), before anything is read or written there."""

    listed = read(path)
    root = Path(root or experiments.ROOT)
    linked = live_link(root, live)
    if linked:
        raise LiveFolderError(f"kayıt kurulmadı: {linked}. Kayıt ölçüm çalışma kopyasının kendi data klasörüne "
                              "kurulur; canlı klasöre hiçbir şey yazılmadı.")
    if root.exists():
        raise experiments.RecordExistsError(f"{root} var: kayıt yalnız yokken kurulur, var olan kayda yazılmaz")
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=f".{root.name}-kurulum-") as tmp:
        side = Path(tmp) / root.name
        _build(side, listed)
        built = experiments.head(side)
        if built != listed.head:
            raise ValueError(f"listenin kurduğu baş ({built[:20]}…) saklanan baş değil ({listed.head[:20]}…); "
                             "hiçbir şey yazılmadı")
        side.rename(root)  # fails if `root` appeared meanwhile
    return built


def check(root: Path, listed: Listed) -> list[str]:
    """Why the registry at `root` does not give N = KAYITLI_N; [] when it does."""

    problems = experiments.verify(root, expected_head=listed.head)
    if problems:
        return problems
    counted = experiments.trial_counts(root)
    wanted = {t.name: 1 for t in listed.trials}
    if counted == wanted:
        return []
    extra = sorted(set(counted) - set(wanted))
    missing = sorted(set(wanted) - set(counted))
    repeated = sorted(n for n in set(counted) & set(wanted) if counted[n] != 1)
    parts = [f"{label}: {', '.join(names)}" for label, names in
             (("listede yok", extra), ("kayıtta yok", missing), ("birden çok çalışma", repeated)) if names]
    return [f"kayıtlı deneme listesiyle tutmuyor: kayıtta {sum(counted.values())} deneme, listede {len(wanted)} "
            f"({'; '.join(parts)})"]


def registered_n(root: Path | str | None = None, path: Path | str | None = None) -> tuple[int | None, str]:
    """(KAYITLI_N, "") when the registry at `root` (default data/deneyler) is the one the list builds, with only
    re-measurements and nothing else after it; (None, why) otherwise. Nothing is written."""

    root = Path(root or experiments.ROOT)
    try:
        listed = read(path)
    except (OSError, ValueError) as exc:
        return None, f"kayıtlı deneme listesi okunamadı ({exc})"
    if not root.exists() or not any(root.iterdir()):
        return None, f"deney kaydında deneme yok ({root.name}; kurulum: {SETUP})"
    problems = check(root, listed)
    if problems:
        return None, f"deney kaydı doğrulanamadı ({root.name}: {problems[0]})"
    return len(listed.trials), ""


def main(argv: list[str] | None = None) -> int:
    from core.infrastructure.console import utf8_output

    utf8_output()
    parser = argparse.ArgumentParser(description="Kayıtlı denemeler: DSR'nin N'si (K-93 (4), K-133 (5), K-137)")
    parser.add_argument("komut", choices=("denetle", "kur", "bas"),
                        help="denetle: N ya da sorun (salt okunur); kur: kayıt yoksa listeden kurar; bas: listenin başı")
    args = parser.parse_args(argv)
    if args.komut == "bas":
        print(head_of(read()))
        return 0
    root = experiments.ROOT
    if args.komut == "kur":
        linked = live_link(root, LIVE)
        if linked:  # stop before anything, even a read of a registry that is the live one
            print(f"kayıt kurulmadı: {linked}. Kayıt ölçüm çalışma kopyasının kendi data klasörüne kurulur "
                  "(bağlantı değil, gerçek bir klasör); canlı klasöre hiçbir şey yazılmadı.")
            return 1
    if args.komut == "kur" and not root.exists():
        print(f"kuruldu: {KAYITLI_N} kayıtlı deneme, baş {install(root, live=LIVE)} ({root})")
        return 0
    n, why = registered_n(root)
    if n is None:
        print(f"N hesaplanmadı: {why}")
        return 1
    print(("zaten kurulu, yazılmadı; " if args.komut == "kur" else "") + f"N = {n} kayıtlı deneme ({root})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["KAYITLI_N", "LIST_FILE", "Listed", "Trial", "check", "head_of", "install", "main", "read", "registered_n"]
