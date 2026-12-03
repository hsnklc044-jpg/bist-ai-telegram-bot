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
(core.backtest.research.store_digest). A file written before these two
columns gets only its header line widened; its rows stay byte for byte.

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
FIELDS = (*FIELDS_V1, "code_version", "data_digest")
SIGNIFICANT = "XU100'den anlamlı yüksek"
UNIVERSE_NAMES = {"pit": "geçmiş üyelik", "today": "bugünkü liste", "a3": "Aşama 3 ön kayıtlı"}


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
    A FIELDS_V1 header is widened in place first: only that line is rewritten, the old rows stay byte for byte
    (pandas reads their two new cells as NaN, csv.DictReader as None). Any other header: ValueError, file untouched."""

    if not path.exists() or path.stat().st_size == 0:
        return False
    with open(path, "rb") as fh:
        first = fh.readline()
    header = tuple(next(csv.reader([first.decode("utf-8", errors="replace").rstrip("\r\n")]), ()))
    if header == FIELDS:
        return True
    if header != FIELDS_V1:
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
    research.store_digest(), K-133 (2); empty when it cannot give one) are written to every row."""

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


def compare(path: Path | str) -> str:
    path = Path(path)
    if not path.exists():
        return "Araştırma geçmişi yok."

    df = pd.read_csv(path)
    runs = sorted(df["run_date"].unique())
    last = df[df["run_date"] == runs[-1]]
    previous = df[df["run_date"] == runs[-2]] if len(runs) > 1 else df.iloc[0:0]

    lines = [f"Araştırma geçmişi: {len(runs)} çalışma, son {runs[-1]}" + (f", önceki {runs[-2]}" if len(runs) > 1 else "")]
    if previous.empty:
        lines.append("İlk kayıt; karşılaştırma bir sonraki çalışmada.")

    tested = df[df["verdict"].notna() & (df["verdict"] != "")]
    for universe, part in last.groupby("universe", sort=False):
        lines += ["", f"[{UNIVERSE_NAMES.get(universe, universe)}] dönem {part['period_start'].iloc[0]} – {part['period_end'].iloc[0]}"]
        for _, row in part.iterrows():
            before = previous[(previous["universe"] == universe) & (previous["strategy"] == row["strategy"])]
            change = ""
            if not before.empty:
                b = before.iloc[0]
                change = f" (önceki {_pct(b['cagr'])})"
                if isinstance(b["verdict"], str) and isinstance(row["verdict"], str) and b["verdict"] != row["verdict"]:
                    change += f" ⚠️ karar değişti: {b['verdict']} → {row['verdict']}"
            verdict = row["verdict"] if isinstance(row["verdict"], str) else ""
            history = tested[(tested["universe"] == universe) & (tested["strategy"] == row["strategy"])]
            count = f"; anlamlı yüksek {int((history['verdict'] == SIGNIFICANT).sum())}/{len(history)} çalışmada" if verdict else ""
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


__all__ = ["append_records", "compare", "current_code_version"]
