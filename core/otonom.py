"""
QuantBIST
The autonomous development's stop switch and its 21:00 summary (the user's 10.11.2026 instruction).

- /otonom_dur writes data/otonom_dur.flag. While a stop flag exists, the autonomous runs (skills `siradaki-is`,
  `surum-kapisi`) merge, install and delete nothing; they only report. The bot itself keeps running.
- /otonom_devam removes the user's flag and the automatic brake's flag (<tools>/cikti/otonom_dur.flag); only
  the user lifts a brake.
- summary_text(): the daily 21:00 message: installs today (from the bot's own start lines), what the autonomous
  run recorded (<tools>/cikti/otonom_gunluk.json: package branches, CI links, rollbacks, maturity, next job),
  the 7 SLOs, whether every local branch equals its GitHub copy and how old the newest copy of the files
  outside the repository is (L, 11.11.2026); on Saturdays the full SLO table. Information only, never a question.
- build_summary() puts the health line under its title (S191, K-132 (6); core/reports/saglik_satiri.py).
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

from core.config.paths import DATA_DIR, LOG_DIR
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)

STOP_FILE = DATA_DIR / "otonom_dur.flag"
TOOLS_DIR = Path(os.environ.get("QUANTBIST_TOOLS_DIR", r"C:\Projeler\QuantBIST-araclar"))
WEEKLY_DIR = LOG_DIR / "haftalik_slo"  # K-17 correction (12.11.2026): the Saturday table also goes to a file


def brake_file() -> Path:
    return TOOLS_DIR / "cikti" / "otonom_dur.flag"


def day_file() -> Path:
    return TOOLS_DIR / "cikti" / "otonom_gunluk.json"


def stopped() -> list[Path]:
    return [p for p in (STOP_FILE, brake_file()) if p.exists()]


def stop(now: datetime, path: Path | None = None) -> str:
    path = Path(path or STOP_FILE)
    if path.exists():
        return f"⏸ Otonom geliştirme zaten durdurulmuş ({path.read_text(encoding='utf-8').strip()}). Açmak için /otonom_devam."
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{now:%d.%m.%Y %H:%M} kullanıcı /otonom_dur\n", encoding="utf-8")
    return ("⏸ Otonom geliştirme durduruldu: birleştirme, canlı kurulum ve silme yapılmaz; yalnız rapor üretilir. "
            "Bot ve günlük rapor normal çalışır. Açmak için /otonom_devam.")


def resume(paths: list[Path] | None = None) -> str:
    found = [p for p in (paths or [STOP_FILE, brake_file()]) if Path(p).exists()]
    if not found:
        return "Otonom geliştirme zaten açık; durdurma bayrağı yok."
    notes = []
    for p in found:
        notes.append(Path(p).read_text(encoding="utf-8", errors="replace").strip()[:200])
        Path(p).unlink()
    return "▶️ Otonom geliştirme yeniden açık. Kaldırılan bayrak: " + " · ".join(n or "boş" for n in notes)


class VersionChange(NamedTuple):
    version: str
    stamp: str  # "YYYY-MM-DD HH:MM:SS", the log's own time
    previous: str | None  # None: the first start line of the kept logs


def version_changes(log_lines: list[str]) -> list[VersionChange]:
    """Every start line of the bot whose version is not the one before it."""

    found, previous = [], None
    for line in log_lines:
        m = re.search(r"QuantBIST v([\d.]+) Telegram bot started", line)
        if not m:
            continue
        if m.group(1) != previous:
            found.append(VersionChange(m.group(1), line[:19], previous))
        previous = m.group(1)
    return found


def installs_today(log_lines: list[str], day: date) -> list[tuple[str, str]]:
    """(version, HH:MM) for every version change of the bot on `day`."""

    return [(c.version, c.stamp[11:16]) for c in version_changes(log_lines)
            if c.previous is not None and c.stamp[:10] == day.isoformat()]


def changelog_title(version: str, changelog: str) -> str:
    # one level of inner brackets belongs to the title: "(S189 (4): ...)" (S190 B1)
    m = re.search(rf"^## v{re.escape(version)} – [^(\n]*\(((?:[^()\n]|\([^()\n]*\))+)\)", changelog, re.M)
    return m.group(1) if m else "CHANGELOG'da başlık yok"


def summary_text(now: datetime, log_lines: list[str], changelog: str, slo_results, record: dict | None,
                 checks: list[str] | None = None) -> str:
    record = record or {}
    lines = [f"🤖 Otonom günlük özet ({now:%d.%m.%Y}) — yalnız bilgi"]
    flags = stopped()
    if flags:
        lines.append("⏸ Durdurma bayrağı açık: birleştirme ve kurulum yok (" + ", ".join(p.name for p in flags) + ")")
    installed = installs_today(log_lines, now.date())
    if installed:
        lines.append("Bugün kurulanlar:")
        ci = record.get("ci", {})
        branches = record.get("branches", {})
        for version, at in installed:
            extra = ""
            if branches.get(version):
                extra += f" · dallar: {', '.join(branches[version])}"
            if ci.get(version):
                extra += f" · CI: {ci[version]}"
            lines.append(f"• v{version} ({at}): {changelog_title(version, changelog)}{extra}")
    else:
        lines.append("Bugün kurulum yok.")
    lines.append(f"Geri dönüş: {record.get('rollbacks', 0)}")
    lines.append("SLO: " + " · ".join(f"{r.state} {r.name}" for r in slo_results))
    if record.get("maturity"):
        lines.append("Olgunluk: " + " · ".join(f"{k} %{v}" for k, v in record["maturity"].items()))
    lines += checks or []
    lines.append(f"Yarın sıradaki iş: {record.get('next') or 'kayıt yok'}")
    if now.weekday() == 5:
        from core.reports import slo

        lines.append("")
        lines.append("Haftalık SLO tablosu:")
        lines += slo.lines(slo_results)
    return "\n".join(lines)


BRANCHES_SHOWN = 10  # names in the line; the summary is one Telegram message (4096 characters)
BRANCH_STATES = ("GitHub ileride", "gönderilmemiş commit", "yerelde okunamadı", "ayrışmış", "karşılaştırılamadı", "GitHub'da yok")


def branches_line(repo: Path | None = None, run=None) -> str:
    """L madde 3: every local branch against its GitHub copy as last seen (refs/remotes/origin).
    Read only; never contacts GitHub. S219: one listing for all branches (before: two git calls for each of 169; on 7
    of 30 evenings one call hit its 30 s limit), then `merge-base` only for a branch that differs. A git error or an
    unknown git warning is never green. The names come in the order of BRANCH_STATES."""

    import os
    import re
    import subprocess

    repo = Path(repo or Path(__file__).resolve().parents[1])
    run = run or (lambda args, **k: subprocess.run(args, cwd=repo, capture_output=True, text=True, encoding="utf-8",
                                                     errors="replace", timeout=30, env={**os.environ, "LC_ALL": "C"}))
    step = "for-each-ref"  # the git step in progress: named in the line when the check fails (05.12.2026: only "TypeError" was left)

    def compared(mine: str, remote: str) -> str:
        nonlocal step
        step = "merge-base"
        for a, b, state in ((mine, remote, "GitHub ileride"), (remote, mine, "gönderilmemiş commit")):
            code = run(["git", "merge-base", "--is-ancestor", a, b]).returncode
            if code == 0:
                return state
            if code != 1:  # 1 is git's "no"; anything else is a failure of this branch only (a missing commit gives 128)
                return f"karşılaştırılamadı, git {code}"
        return "ayrışmış"

    try:
        out = run(["git", "for-each-ref", "refs/heads", "refs/remotes/origin", "--format=%(refname) %(objectname)"])
        if out.returncode != 0:
            raise RuntimeError(f"git {out.returncode}")
        refs = dict(line.split(" ", 1) for line in out.stdout.splitlines() if line.strip())
        local = {r.removeprefix("refs/heads/"): sha for r, sha in refs.items() if r.startswith("refs/heads/")}
        # a broken ref is not listed; git only warns about it (S154)
        warnings = [line for line in (out.stderr or "").splitlines() if line.strip()]
        named = [re.search(r"ignoring (?:broken ref|ref with broken name) refs/heads/(.+)$", line) for line in warnings]
        unreadable = {m.group(1).strip() for m in named if m} - set(local)
        unknown = None in named
        names = sorted({*local, *unreadable})
        if not names:
            raise RuntimeError("no branch")
        found = []
        for name in names:
            mine, remote = local.get(name), refs.get(f"refs/remotes/origin/{name}")
            if mine is None:
                found.append((name, "yerelde okunamadı"))
            elif remote is None:
                found.append((name, "GitHub'da yok"))
            elif mine != remote:
                found.append((name, compared(mine, remote)))
        found.sort(key=lambda item: BRANCH_STATES.index(item[1].split(",")[0]))
        problems = [f"{name} ({state})" for name, state in found]
    except Exception as exc:  # noqa: BLE001 - the summary must still go out
        why = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__  # RuntimeError: ours, "git 128"
        return f"⚠️ Dallar: kontrol edilemedi ({why}, adım: {step})"
    if not problems and unknown:
        return f"⚠️ Dallar: {len(names)} dal okundu, git uyarı verdi; liste eksik olabilir"
    if not problems:
        return f"✅ Dallar: {len(names)} yerel dal GitHub'daki kopyasıyla aynı"
    more = len(problems) - BRANCHES_SHOWN
    return (f"⚠️ Dallar: {len(names)} dalın {len(problems)}'ü farklı: " + ", ".join(problems[:BRANCHES_SHOWN])
            + (f" … ve {more} dal daha" if more > 0 else "") + ("; git uyarı verdi" if unknown else ""))


OUTSIDE_PATTERN = "quantbist_depo_disi_*.zip"
OUTSIDE_MAX_DAYS = 7


def outside_copy_line(folder: Path | None, now: datetime) -> str:
    """L madde 3: the newest copy of the files outside the repository in the backup folder."""

    try:
        if folder is None:
            from core.backup import backup_dir

            folder = backup_dir()
        copies = sorted(Path(folder).glob(OUTSIDE_PATTERN), key=lambda p: p.stat().st_mtime)
    except OSError:
        copies = []
    if not copies:
        return "⚠️ Depo dışı dosyalar: yedekte kopyası yok"
    at = datetime.fromtimestamp(copies[-1].stat().st_mtime, tz=now.tzinfo)
    days = (now - at).days
    mark = "✅" if days <= OUTSIDE_MAX_DAYS else "⚠️"
    return f"{mark} Depo dışı dosyalar: son kopya {at:%d.%m} ({days} gün önce)"


ROTATED_LOGS = 5  # logger.py RotatingFileHandler backupCount; a test keeps the two equal (merkez 17.12, S178)


def build_summary(now: datetime) -> str:
    from core.reports import slo

    # S178: the log rotates at 5 MB (logger.py backupCount=5); the previous version's start line can sit in a
    # rotated file, so read the backups oldest first and the current log last.
    log: list[str] = []
    for name in [f"quantbist.log.{n}" for n in range(ROTATED_LOGS, 0, -1)] + ["quantbist.log"]:
        path = LOG_DIR / name
        if path.exists():
            log += path.read_text(encoding="utf-8", errors="replace").splitlines()
    root = Path(__file__).resolve().parents[1]
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8") if (root / "CHANGELOG.md").exists() else ""
    try:
        record = json.loads(day_file().read_text(encoding="utf-8"))
        if record.get("day") != now.date().isoformat():
            nxt = record.get("next")
            day = date.fromisoformat(record.get("day") or "1970-01-01")
            if nxt and (now.date() - day).days >= 2:  # a record nobody updated (DUZELTME S26, 27.11.2026)
                nxt += f" (⚠️ kayıt {day:%d.%m} tarihli, güncel değil)"
            record = {"next": nxt}
    except (OSError, ValueError):
        record = None
    checks = [branches_line(), outside_copy_line(None, now)]
    text = summary_text(now, log, changelog, slo.measure(now), record, checks=checks)
    # S191: last, so a summary that crashes leaves no health file of today; the line never stops the summary
    try:
        from core.reports import saglik_satiri

        return saglik_satiri.add(text, now, log)
    except Exception:  # noqa: BLE001
        logger.warning("Health line failed", exc_info=True)
        title, _, rest = text.partition("\n")
        return f"{title}\n🔴 Sağlık: doğrulanmadı\n{rest}"


def save_weekly(now: datetime, text: str) -> Path | None:
    """Saturday: the summary with the weekly SLO table, also as logs/haftalik_slo/YYYY-MM-DD.txt (K-17).

    Other days write nothing. The folder is in logs/ (not tracked by git); the bot never writes into docs/."""

    if now.weekday() != 5:
        return None
    path = WEEKLY_DIR / f"{now:%Y-%m-%d}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    return path


__all__ = ["STOP_FILE", "brake_file", "branches_line", "build_summary", "changelog_title", "installs_today", "resume", "save_weekly", "stop",
           "stopped", "summary_text", "version_changes"]
