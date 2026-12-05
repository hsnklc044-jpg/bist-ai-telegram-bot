"""
QuantBIST
Research history: every weekly research table, kept and compared.

    python -m core.backtest.research --records history.csv   # append this run
    python -m core.backtest.history history.csv              # this run vs the previous one

The GitHub workflow keeps history.csv and the full text reports on the
`research-results` branch, so results outlive the 90-day Actions logs.

Every row also says which code and which data it was measured with
(VERI_DENETIMI_1911 #10): `code_version` is core.__version__ plus the
commit of the checkout that ran (12 characters, "-kirli" with
uncommitted changes; current_code_version); `data_digest` is
K-133 (2)'s data digest, given by the caller: the raw daily price
store before HOLDOUT_START, as `provenance daily` / `show` print it
(core.backtest.research.store_digest). `benchmark` (S93 (5)) names the
index `excess` and `verdict` were measured against: the XU100 getiri
endeksi for research (official files: measured on this PC, since
official data is not carried to GitHub, ANAYASA Md. 4), the price index
XU100.IS for phase3 and a4; a row from before the column was measured
against XU100.IS. `index_digest` (S93 second eye, 03.12.2026) is the
SHA-256 of the official XU100 getiri endeksi a research run read
(sessions before HOLDOUT_START, as on the report's "Veri özeti" line;
empty when it read none, and for phase3 and a4), and `data_options` the
--price-fixes and --exclude-suspects files it used, each by name and
the first 12 characters of its SHA-256 (empty without options), so
data_digest itself stays K-133 (2)'s store digest. `label` (merkez,
05.12.2026) is SEEN_PERIOD, "bilgi (görülmüş dönem)", on every row of a
research run measured only before HOLDOUT_START (the period already
seen: information only; core.backtest.research.seen_label), on the a3
rows with no official verdict (pending H1, information row), on every
row of an a3 hypothesis re-measured after its first verdict row in the
registered history.csv (phase3.official_rows), on a4's information rows
on every run, and on the H4/H5 rows of every a4 run but its official
scan, the first a4 run in the registered history.csv (a4.official_scan).
A run without --records is a re-measurement too. A row with an official
screening verdict (the first verdict row of an a3 hypothesis, the
official scan's H4/H5) has none, so a rejection stays binding (task 6;
merkez, 06.12.2026). A file written before these columns gets only its
header line widened; its rows stay byte for byte.

Looking at the same strategies every week is itself repeated testing:
a single week that comes out "significant" is not evidence. The
comparison therefore also shows in how many runs each strategy was
significant.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import os
from pathlib import Path

import pandas as pd

from core.market.calendar import now_istanbul

# the columns until VD #10 (02.12.2026): a file with exactly this header is widened in place
FIELDS_V1 = (
    "run_date", "universe", "period_start", "period_end", "strategy", "cagr", "max_drawdown",
    "sharpe", "trades", "excess", "excess_low", "excess_high", "level", "verdict",
)
# VD #10: which code and which data each row was measured with; new columns only ever go at the end
FIELDS_V2 = (*FIELDS_V1, "code_version", "data_digest")
# S93 (5): the index `excess` and `verdict` were measured against (ölçüt)
FIELDS_V3 = (*FIELDS_V2, "benchmark")
# S93 second eye (03.12.2026): the official return index a research run read, and the data options it used
FIELDS_V4 = (*FIELDS_V3, "index_digest", "data_options")
# merkez (05.12.2026, K-118): the run's label, SEEN_PERIOD on a research run measured before HOLDOUT_START
FIELDS = (*FIELDS_V4, "label")
SIGNIFICANT = "XU100'den anlamlı yüksek"
UNMEASURED = "ölçülemedi"
SEEN_PERIOD = "bilgi (görülmüş dönem)"  # merkez (05.12.2026): a result on the period already seen is information
RETURN_INDEX = "XU100 getiri endeksi"  # research since D2 (B-007, K-134): official files, measured on this PC
PRICE_INDEX = "XU100 fiyat endeksi"  # XU100.IS: phase3 and a4 (K-133 (4)), and every row before the column
UNIVERSE_NAMES = {"pit": "geçmiş üyelik", "today": "bugünkü liste", "a3": "Aşama 3 ön kayıtlı", "a4": "a4 ön kayıtlı"}
# merkez (06.12.2026): the pre-registered screenings, whose first verdict row per hypothesis is the official one
PREREGISTERED = ("a3", "a4")
# S104 (b): a renamed row's old name -> its name now. Rows are never rewritten, so compare() reads an old name as
# the new one: S93 (4) named the research table's price-index hold row (XU100.IS, the same series as before).
ALIASES = {"XU100 al-tut": "XU100 al-tut (fiyat endeksi)"}


def _cell(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def current_code_version() -> str:
    """core.__version__ + the commit of the checkout `core` was imported from (core.analytics.provenance.code_version,
    first 12 characters), on this PC as on GitHub Actions: 0.99.178+abc123def456. "-kirli" when that checkout had
    uncommitted changes (the commit alone does not name the code that ran), "-durum-bilinmiyor" when git could not
    tell. Only without git does GITHUB_SHA stand in for the commit; with neither, "+commit-bilinmiyor" (S93 (2))."""

    from core.analytics import provenance

    code = provenance.code_version()
    commit = code.commit if code.commit != "bilinmiyor" else os.environ.get("GITHUB_SHA", "").strip()
    if not commit:
        return f"{code.version}+commit-bilinmiyor"
    state = {True: "", False: "-kirli", None: "-durum-bilinmiyor"}[code.clean]
    return f"{code.version}+{commit[:12]}{state}"


def _header_line(fields) -> bytes:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerow(fields)  # byte for byte what DictWriter.writeheader writes
    return out.getvalue().encode("utf-8")


def _has_header(path: Path) -> bool:
    """True when the file starts with the FIELDS header; False for a missing or empty file (header still to write).
    A FIELDS_V1, FIELDS_V2, FIELDS_V3 or FIELDS_V4 header is widened in place first: only that line is rewritten, the old
    rows stay byte for byte (pandas reads their new cells as NaN, csv.DictReader as None). Any other header: ValueError,
    file untouched."""

    if not path.exists() or path.stat().st_size == 0:
        return False
    with open(path, "rb") as fh:
        first = fh.readline()
    header = tuple(next(csv.reader([first.decode("utf-8", errors="replace").rstrip("\r\n")]), ()))
    if header == FIELDS:
        return True
    if header not in (FIELDS_V1, FIELDS_V2, FIELDS_V3, FIELDS_V4):
        raise ValueError(f"{path}: ilk satır araştırma geçmişinin ne eski ne yeni başlığı; dosyaya dokunulmadı "
                         f"({','.join(header)[:200]!r})")
    rest = path.read_bytes()[len(first):]
    widened = path.with_name(path.name + ".tmp")
    widened.write_bytes(_header_line(FIELDS) + rest)
    os.replace(widened, path)  # the whole new file or the old one, never half of it
    return True


def append_records(records: list[dict], path: Path | str, run_date: str | None = None, *,
                   code_version: str | None = None, data_digest: str = "") -> int:
    """One row per record. `code_version` (default current_code_version()) and `data_digest` (the caller's
    research.store_digest(), K-133 (2); empty when it cannot give one) are written to every row; a record's own
    `benchmark`, `index_digest`, `data_options` and `label` as given (empty when it has none)."""

    path = Path(path)
    run_date = run_date or now_istanbul().strftime("%Y-%m-%d %H:%M")
    code_version = current_code_version() if code_version is None else code_version
    path.parent.mkdir(parents=True, exist_ok=True)
    ready = _has_header(path)  # before anything is written: an unknown header stops here

    with open(path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        if not ready:
            writer.writeheader()
        for record in records:
            row = {**record, "run_date": run_date, "code_version": code_version, "data_digest": data_digest}
            writer.writerow({k: _cell(row.get(k)) for k in FIELDS})

    return len(records)


def _pct(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{x * 100:+.1f}%"


def _benchmark(value) -> str:
    """The row's ölçüt; an empty cell is a row written before the column, all measured against XU100.IS."""

    return value if isinstance(value, str) and value else PRICE_INDEX


def _official(df: pd.DataFrame, universe: str, name: str) -> str:
    """The verdict of the official row behind a row of a pre-registered screening, as compare() reads it: the first
    row of `universe` under `name` (ALIASES applied) with a verdict and no label. An official row never carries the
    label, and every row without an official verdict (pending, information, re-measurement) has carried it since
    05-06.12.2026; the file is only ever appended to, so this is the first verdict row (merkez, 06.12.2026: a3's
    27.10.2026 rows, a4's official scan), not the previous row. "-" when there is none."""

    rows = df[(df["universe"] == universe) & (df["_name"] == name) & ~df["_labelled"]]
    return next((v for v in rows["verdict"] if isinstance(v, str) and v), "-")


def _changed(before, row) -> bool:
    """Both rows carry a verdict, and the verdicts differ."""

    return (isinstance(before["verdict"], str) and isinstance(row["verdict"], str)
            and before["verdict"] != row["verdict"])


def compare(path: Path | str) -> str:
    """This run against the previous one. A verdict against another benchmark is not a changed decision (S93 (5));
    "anlamlı yüksek k/n" counts the runs against the row's own benchmark that were measured (not "ölçülemedi").
    Rows are matched by name with ALIASES applied (S104 (b)); each row is shown under the name it was written with.
    In a pre-registered screening (a3, a4) a labelled row (a re-measurement) is never a changed decision either: beside
    an unlabelled row, and beside another labelled one, it says "yeniden ölçüm; resmî sonuç: <verdict>", the verdict
    of the official row, the first verdict row (_official), not the previous row; after a labelled row with another
    result it also says "(önceki yeniden ölçüm: X → Y, bilgi)", since neither is an official verdict (merkez,
    06.12.2026). The rows of every other universe (a research row from before the label column has none) compare as
    before."""

    path = Path(path)
    if not path.exists():
        return "Araştırma geçmişi yok."

    df = pd.read_csv(path)
    df["benchmark"] = df["benchmark"].map(_benchmark) if "benchmark" in df.columns else PRICE_INDEX
    df["_name"] = df["strategy"].map(lambda name: ALIASES.get(name, name))  # the key rows are matched by
    # merkez (05-06.12.2026): a labelled row (SEEN_PERIOD) carries no official verdict; an empty cell reads as NaN
    df["_labelled"] = df["label"].map(lambda v: isinstance(v, str) and v != "") if "label" in df.columns else False
    runs = sorted(df["run_date"].unique())
    last = df[df["run_date"] == runs[-1]]
    previous = df[df["run_date"] == runs[-2]] if len(runs) > 1 else df.iloc[0:0]

    lines = [f"Araştırma geçmişi: {len(runs)} çalışma, son {runs[-1]}" + (f", önceki {runs[-2]}" if len(runs) > 1 else "")]
    if previous.empty:
        lines.append("İlk kayıt; karşılaştırma bir sonraki çalışmada.")

    tested = df[df["verdict"].notna() & (df["verdict"] != "") & (df["verdict"] != UNMEASURED)]
    for universe, part in last.groupby("universe", sort=False):
        lines += ["", f"[{UNIVERSE_NAMES.get(universe, universe)}] dönem {part['period_start'].iloc[0]} – "
                      f"{part['period_end'].iloc[0]} · ölçüt {', '.join(dict.fromkeys(part['benchmark']))}"]
        for _, row in part.iterrows():
            before = previous[(previous["universe"] == universe) & (previous["_name"] == row["_name"])]
            change = ""
            if not before.empty:
                b = before.iloc[0]
                change = f" (önceki {_pct(b['cagr'])})"
                if b["benchmark"] != row["benchmark"]:
                    change += f" ölçüt değişti: {b['benchmark']} → {row['benchmark']}; karar karşılaştırılmaz"
                elif universe in PREREGISTERED and (b["_labelled"] or row["_labelled"]):
                    # merkez (06.12.2026): a labelled row is a re-measurement, never a changed decision; the official
                    # row's result stays, and a change between two re-measurements is shown as information
                    change += f" yeniden ölçüm; resmî sonuç: {_official(df, universe, row['_name'])}"
                    if b["_labelled"] and row["_labelled"] and _changed(b, row):
                        change += f" (önceki yeniden ölçüm: {b['verdict']} → {row['verdict']}, bilgi)"
                elif _changed(b, row):
                    change += f" ⚠️ karar değişti: {b['verdict']} → {row['verdict']}"
            verdict = row["verdict"] if isinstance(row["verdict"], str) else ""
            history = tested[(tested["universe"] == universe) & (tested["_name"] == row["_name"])
                             & (tested["benchmark"] == row["benchmark"])]
            count = (f"; anlamlı yüksek {int((history['verdict'] == SIGNIFICANT).sum())}/{len(history)} çalışmada"
                     if verdict and len(history) else "")  # no count when no run against this benchmark was measured
            lines.append(f"  {row['strategy']}: yıllık {_pct(row['cagr'])}{change}" + (f" | {verdict}{count}" if verdict else ""))

    lines += [
        "",
        "Not: aynı stratejilere her hafta bakmak da çoklu denemedir; tek bir haftanın 'anlamlı' "
        "sonucu kanıt sayılmaz, sürekliliğine bakılır.",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Compare the latest research run with the previous one.")
    parser.add_argument("history", help="history.csv written by core.backtest.research --records")
    args = parser.parse_args(argv)
    print(compare(args.history))


if __name__ == "__main__":
    main()


__all__ = ["PRICE_INDEX", "RETURN_INDEX", "SEEN_PERIOD", "append_records", "compare", "current_code_version"]
