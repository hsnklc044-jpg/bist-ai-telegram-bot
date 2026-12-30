"""Install the newest QuantBIST release whose CI passed, safely and unattended (Windows PC).

    .venv\\Scripts\\python.exe scripts\\guncelle.py [--no-restart]     (from the project folder)

Run by the "QuantBIST Guncelle" task from 07:40 once an hour (DECISIONS K-27, K-29, K-71;
scripts/register_update_task.ps1). The project is the folder this script is in. A git clone is
moved by fast-forward to the green commit (never another branch, never over local changes;
rollback = back to the old commit); an unpacked folder is updated by copying as before.
18:00–20:00 it waits for the daily report. Steps, each one a
gate (a failure stops before the live folder changes):
0. S140: no install in the session (09:40-18:15 on a session day), 18:00-20:00 or in the 23:40 run
   (scripts/kurulum_kurali.py, shared with the release gate); asked again after step 5.
1. The newest commit of the branch whose CI run succeeded (GitHub API); its version must be
   newer than the installed one, else nothing to do. A red or running CI is never installed.
   S235: no install while a stop flag exists (the owner's data/otonom_dur.flag or the automatic brake's
   cikti/otonom_dur.flag); asked again after step 5 and right before the bot's stop. Told once per flag.
   S140: the release gate must have recorded exactly this commit (cikti/kapi_onay.jsonl of the
   tools folder); without the record nothing is installed and the owner is told once.
   A git clone is checked and fetched here, while the bot runs: right branch, clean tree,
   git fetch, and the green commit must be a fast-forward of HEAD (KUSURLAR S159, 08.12.2026:
   the bot was stopped 6 min 36 s for a fetch that failed). Only then can step 7 stop the bot.
2. Back up the personal records (core.backup).
3. Download and extract exactly that commit next to the project.
4. requirements.lock changed -> test the new packages in a throwaway venv first.
5. Staging: copy the release plus the live data (.env excluded) to a temporary folder, run
   ruff and the tests there.
6. Snapshot the live code (personal files excluded), copy the release in.
7. Restart the Telegram bot through its task and check it stays up; if it does not, put the
   snapshot back and start the old version again.
8. Every outcome except "nothing new" goes to Telegram (bildir.py).
A commit whose trial copy (step 5) failed is remembered and not tested again (audit B-061, 21.11: the same
failure was tested and sent 11 times); the next runs end quietly with "ATLANDI" until a newer green commit.
The same GitHub refusal ("KOTA DOLU" or "REDDEDİLDİ", B-039) is told once while it lasts; once GitHub answers
again, the next refusal is told again (KUSURLAR S75, 30.11.2026). Any other HTTP error GitHub answers (401, 404,
a 5xx that lasts 3.5 minutes) is "GITHUB HATASI <code>", told the same way; only a lost network ("BAĞLANTI YOK")
stays quiet (KUSURLAR S160, 08.12.2026).
Each run (never a manual --no-restart one) first checks that the bot runs (audit B-041): no bot process and no
heartbeat for 10 minutes means it died; it is started again through its task and the owner is told.

Personal files (.env, watchlist.json, logs, backups) are never copied over.
The last line printed is a one-line summary; the full log goes to
C:\\Projeler\\QuantBIST_otomasyon\\logs\\guncelle_<time>.log.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))  # this folder: loaded by path in the tests
import kurulum_kurali as kural  # noqa: E402
from kurulum_kurali import report_window  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]  # the folder this script is in (04.11: QuantBIST-yeni, a git clone)
HOME = PROJECT.parent
AUTO = HOME / "QuantBIST_otomasyon"  # lock and logs (outside the project)
PYTHON = PROJECT / ".venv" / "Scripts" / "python.exe"
PYTHONW = PROJECT / ".venv" / "Scripts" / "pythonw.exe"
BRANCH = "claude/borsa-bot-creation-n7nmc9"
REPO = "hsnklc044-jpg/bist-ai-telegram-bot"
API = f"https://api.github.com/repos/{REPO}/actions/workflows/ci.yml/runs"

# never copied from a release into the live folder
EXCLUDE_FILES = [".env", "watchlist.json"]
EXCLUDE_DIRS = [".venv", "logs", "backups", ".git"]
# left out of the code snapshot (personal or bulky, and never overwritten anyway)
SNAPSHOT_EXCLUDE_DIRS = [".venv", "logs", "data", ".git", "__pycache__", ".pytest_cache", ".ruff_cache"]
QUIET = ("GÜNCEL", "MEŞGUL", "BEKLİYOR", "BAĞLANTI YOK", "ATLANDI")  # no network: Telegram cannot be reached either  # outcomes that are not worth a message

CLOSED = "BOT KAPALI, elle bakılmalı."  # the message's end when start_bot() said no
ENV = {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
LOG: list[str] = []


def failed_names(output: str, limit: int = 3) -> str:
    """The failed tests of a pytest run, short, for the Telegram line (05.11.2026: it said only "1 failed")."""

    names = [line.split(" - ")[0].removeprefix("FAILED ").removeprefix("tests/").strip()
             for line in output.splitlines() if line.startswith("FAILED ")]
    shown = ", ".join(names[:limit])
    return shown + (f" (+{len(names) - limit})" if len(names) > limit else "")


def log(msg: str) -> None:
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    LOG.append(line)


def fetch(url: str) -> bytes:
    headers = {"User-Agent": "QuantBIST-guncelle"}
    if url.startswith(API):  # the API's media type only for the API (not the zip or raw file)
        headers["Accept"] = "application/vnd.github+json"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def version_of(text: str) -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not m:
        raise RuntimeError("sürüm numarası okunamadı")
    return m.group(1)


def newer(candidate: str, installed: str) -> bool:
    return tuple(int(x) for x in candidate.split(".")) > tuple(int(x) for x in installed.split("."))


def latest_green(get=fetch) -> str | None:
    """SHA of the newest commit on BRANCH whose CI run succeeded; None if there is none."""

    query = urllib.parse.urlencode({"branch": BRANCH, "status": "success", "per_page": 1})
    runs = json.loads(get(f"{API}?{query}")).get("workflow_runs") or []
    for run_ in runs:
        if run_.get("head_branch") == BRANCH and run_.get("conclusion") == "success":
            return run_["head_sha"]
    return None


def version_url(sha: str) -> str:
    return f"https://raw.githubusercontent.com/{REPO}/{sha}/core/__init__.py"


def zip_url(sha: str) -> str:
    return f"https://github.com/{REPO}/archive/{sha}.zip"


def should_notify(summary: str) -> bool:
    return not summary.startswith(QUIET)


FAILED_NAME = "basarisiz_surum.json"  # B-061: the green commit whose trial copy failed


def failed_path() -> Path:
    """Next to the lock and logs, outside the project (read at call time: AUTO may differ in tests)."""

    return AUTO / FAILED_NAME


def failed_before(sha: str) -> bool:
    """B-061: this exact commit already failed its trial copy and the owner was told; a broken file means "test it"."""

    try:
        return json.loads(failed_path().read_text(encoding="utf-8")).get("sha") == sha
    except (OSError, ValueError, AttributeError):
        return False


def remember_failed(sha: str, version: str) -> None:
    record = {"sha": sha, "surum": version, "zaman": f"{datetime.now():%Y-%m-%d %H:%M}"}
    failed_path().write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")


REFUSED_NAME = "github_reddi.json"  # S75: the GitHub refusal the owner was told, while it lasts
REFUSAL_KINDS = ("KOTA DOLU", "REDDEDİLDİ", "GITHUB HATASI")


def refusal_kind(summary: str) -> str | None:
    """The kind is the summary's head: "KOTA DOLU", "REDDEDİLDİ" or, with its code, "GITHUB HATASI 404" (S160:
    another code is news)."""

    return summary.split(":", 1)[0] if summary.startswith(REFUSAL_KINDS) else None


def told_refusal() -> str | None:
    """S75: the kind of GitHub refusal the owner already heard about; a broken file means "tell again"."""

    try:
        return json.loads((AUTO / REFUSED_NAME).read_text(encoding="utf-8")).get("tur")
    except (OSError, ValueError, AttributeError):
        return None


def remember_refusal(kind: str) -> None:
    record = {"tur": kind, "zaman": f"{datetime.now():%Y-%m-%d %H:%M}"}
    (AUTO / REFUSED_NAME).write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")


def forget_refusal() -> None:
    """GitHub answered: a later refusal is news again. Never fatal."""

    try:
        (AUTO / REFUSED_NAME).unlink(missing_ok=True)
    except OSError as exc:
        log(f"GitHub reddi kaydı silinemedi: {exc}")


def failure_reason(proc: subprocess.CompletedProcess) -> str:
    """S228: why bildir.py failed: the exception's type and the HTTP status only. The message text can hold the URL
    with the token, so nothing else of it is ever taken."""

    for line in reversed(proc.stderr.splitlines()):
        m = re.match(r"(?:\w+\.)*([A-Z][A-Za-z]*(?:Error|Exception|Timeout|Expired|Refused))(?::|$)", line)
        if m:
            status = re.search(r"\bHTTP (\d{3})\b", line)
            return m.group(1) + (f", HTTP {status.group(1)}" if status else "")
    return f"çıkış kodu {proc.returncode}"


def notify(summary: str) -> bool:
    """The result to Telegram; a failed message is logged, never fatal. True when bildir.py sent it (S75)."""

    mark = len(LOG)
    try:
        proc = run([str(PYTHON), str(Path(__file__).with_name("bildir.py")), summary], cwd=PROJECT, timeout=120)
        reason = None if proc.returncode == 0 else failure_reason(proc)
    except Exception as exc:  # noqa: BLE001
        reason = type(exc).__name__
    del LOG[mark:]  # S228: bildir.py's own output never goes to the log file
    if reason:
        log(f"Telegram'a bildirilemedi: {reason}")
    return reason is None


def run(cmd: list, cwd: Path, timeout: int = 900) -> subprocess.CompletedProcess:
    import os

    env = {**os.environ, **ENV}
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
    log(f"$ {' '.join(str(c) for c in cmd)} -> {proc.returncode}")
    for t in tail:
        LOG.append("    " + t)
    return proc


NETWORK_WAITS = (30, 60, 120)  # seconds; 04.11.2026: the task started before the network (getaddrinfo)


class NoNetwork(RuntimeError):
    pass


class GitHubRefused(RuntimeError):
    """B-039: GitHub answered 403 or 429, so the network works and this is not NoNetwork. Over a rate limit
    GitHub's docs say: x-ratelimit-remaining is 0, do not ask again before x-ratelimit-reset (UTC epoch
    seconds) or retry-after seconds; asking while limited may get the client banned. Asked once per run."""

    def __init__(self, code: int, remaining: str | None, reset: datetime | None, retry_after: int | None):
        super().__init__(f"HTTP {code}")
        self.code, self.remaining, self.reset, self.retry_after = code, remaining, reset, retry_after

    @property
    def quota(self) -> bool:
        return self.code == 429 or self.remaining == "0" or self.retry_after is not None


def refused(exc: urllib.error.HTTPError) -> GitHubRefused:
    headers = exc.headers or {}
    reset, after = headers.get("x-ratelimit-reset") or "", headers.get("retry-after") or ""
    return GitHubRefused(exc.code, headers.get("x-ratelimit-remaining"),
                         datetime.fromtimestamp(int(reset)) if reset.isdigit() else None,
                         int(after) if after.isdigit() else None)


def refused_summary(exc: GitHubRefused, installed: str) -> str:
    """Not a quiet outcome: the owner hears that the install waits for GitHub's quota (B-039)."""

    if not exc.quota:
        return f"REDDEDİLDİ: GitHub API HTTP {exc.code} (kota başlığı yok); v{installed} çalışmaya devam ediyor."
    wait = (f"sıfırlanma {exc.reset:%H:%M}" if exc.reset else
            f"{exc.retry_after} sn beklenmeli" if exc.retry_after is not None else "en az bir dakika beklenmeli")
    return (f"KOTA DOLU: GitHub API HTTP {exc.code} (kalan {exc.remaining or '?'}, {wait}); bu çalışmada yeniden "
            f"sorulmadı, kurulum sonraki saatlik çalışmaya kalır. v{installed} çalışmaya devam ediyor.")


class GitHubError(RuntimeError):
    """S160 (KUSURLAR 08.12.2026): GitHub answered with an HTTP error other than B-039's 403/429 (401, 404, 5xx),
    so the network works and this is not NoNetwork. A 401 or 404 is not asked again in the run; a 5xx (GitHub's
    own trouble) is waited for like a network error first and becomes this only if it lasts."""

    def __init__(self, code: int, reason: str):
        super().__init__(f"HTTP {code}")
        self.code, self.reason = code, reason


def github_error_summary(exc: GitHubError, installed: str) -> str:
    """Not a quiet outcome (S160): a private or renamed repository answers 404 and would stop updates silently."""

    why = {401: "kimlik doğrulaması istendi",
           404: "depo ya da CI iş akışı bulunamadı; depo gizlenmiş ya da adı değişmiş olabilir"}.get(exc.code)
    if why is None:
        why = "GitHub sunucu hatası, 3,5 dakika sürdü" if exc.code >= 500 else (exc.reason or "beklenmeyen cevap")
    return (f"GITHUB HATASI {exc.code}: GitHub API HTTP {exc.code} ({why}); ağ var, kurulum yapılmadı. "
            f"v{installed} çalışmaya devam ediyor.")


def with_network(fn, sleep=None):
    """Run `fn` (a GitHub request); on a network error wait and try again, then give up clearly. A 403 or 429
    answer is GitHubRefused at once, never retried (B-039). Any other HTTP error is GitHub's answer, not a lost
    network (S160): a 5xx is waited for like a network error, then GitHubError; any other code is GitHubError at
    once."""

    sleep = sleep or time.sleep
    for i, pause in enumerate((*NETWORK_WAITS, None)):
        try:
            return fn()
        except OSError as exc:  # URLError is an OSError: DNS, refused, timeout; HTTPError is a URLError
            http = exc.code if isinstance(exc, urllib.error.HTTPError) else None
            if http in (403, 429):
                error = refused(exc)
                log(f"GitHub HTTP {exc.code}: {'kota dolu' if error.quota else 'reddedildi'} (kalan "
                    f"{error.remaining or '?'}); ağ var, yeniden sorulmaz")
                raise error from exc
            if http is not None and (http < 500 or pause is None):
                log(f"GitHub HTTP {http}: GitHub hatası ({exc.reason}); ağ var, "
                    + ("yeniden sorulmaz" if http < 500 else "denemeler bitti"))
                raise GitHubError(http, str(exc.reason)) from exc
            if pause is None:
                raise NoNetwork(str(exc)) from exc
            what = f"GitHub HTTP {http} (sunucu hatası)" if http else f"ağ yok ({exc})"
            log(f"{what}; {pause} sn sonra yeniden denenecek ({i + 1}/{len(NETWORK_WAITS)})")
            sleep(pause)
    raise AssertionError("unreachable")  # pragma: no cover


def locks_differ(a: Path, b: Path) -> bool:
    """The package lists differ in content (line endings ignored: the Windows clone has CRLF)."""

    def lines(p: Path) -> list[str]:
        return [x.strip() for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    return lines(a) != lines(b)


def session_day(day: date) -> bool:
    """The project's calendar; when it cannot be read every weekday counts as a session day, so the session stays
    closed and the weekend open (a broken release is repaired at the weekend)."""

    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.append(root)
    try:
        from core.market.calendar import is_session_day

        return is_session_day(day)
    except Exception as exc:  # noqa: BLE001 - never stops the updater
        log(f"takvim okunamadı ({type(exc).__name__}: {exc}); hafta içi seans günü sayıldı")
        return day.weekday() < 5


def closed_hour(now: datetime, start: bool = True) -> str | None:
    """S140: why no install may run now, or None. `start`: a run that begins (the 23:40 run is closed); after the
    trial copy a 22:40 run may still finish after 23:00."""

    if report_window(now):
        return "rapor saati (18:00–20:00)"
    ok, why = (kural.window_ok if start else kural.hours_ok)(now, session_day(now.date()))
    return None if ok else why


INSTALL_TIME = timedelta(minutes=5)  # packages, snapshot, stop, merge and the 45 s wait of start_bot


def flag_paths() -> tuple[Path, Path]:
    """The release gate's STOP_FLAGS (S235; read at call time: PROJECT and HOME may differ in tests)."""

    return PROJECT / "data" / "otonom_dur.flag", HOME / "QuantBIST-araclar" / "cikti" / "otonom_dur.flag"


def stop_flags() -> dict[str, str]:
    """{path: its name in the message} of the flags that exist; a path that cannot be read counts as a flag."""

    found = {}
    for path in flag_paths():
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            found[str(path)] = f"{path.parent.name}/{path.name} okunamadı ({type(exc).__name__}), var sayıldı"
        else:
            found[str(path)] = f"{path.parent.name}/{path.name}"
    return found


FLAGS_NAME = "bayrak_bildirimi.json"  # S235: the flags the owner was told about, while they exist


def told_flags() -> set[str]:
    try:
        return set(json.loads((AUTO / FLAGS_NAME).read_text(encoding="utf-8"))["yollar"])
    except (OSError, ValueError, TypeError, KeyError):
        return set()


def remember_flags(paths: set[str]) -> None:
    (AUTO / FLAGS_NAME).write_text(json.dumps({"yollar": sorted(paths)}, ensure_ascii=False), encoding="utf-8")


def flagged() -> tuple[str | None, set[str] | None]:
    """S235: (why no install may run, the flags to remember once the owner is told); the second is None when every flag
    was told before. A flag that is gone is forgotten, so the next one is news."""

    present, told = stop_flags(), told_flags()
    if told - set(present):
        try:
            remember_flags(told & set(present))
        except OSError as exc:
            log(f"bayrak bildirimi kaydı yenilenemedi: {exc}")
    if not present:
        return None, None
    return f"durdurma bayrağı var ({'; '.join(present.values())})", set(present) if set(present) - told else None


def approval_record() -> Path:
    """Where the release gate leaves its record (read at call time: HOME may differ in tests)."""

    return kural.approval_record(HOME / "QuantBIST-araclar" / "cikti")


def gate_approved(sha: str) -> bool:
    return kural.approved(approval_record(), sha)


UNAPPROVED_NAME = "onaysiz_surum.json"  # S140: the commit without the gate's record the owner was told about


def told_unapproved(sha: str) -> bool:
    try:
        return json.loads((AUTO / UNAPPROVED_NAME).read_text(encoding="utf-8")).get("sha") == sha
    except (OSError, ValueError, AttributeError):
        return False


def remember_unapproved(sha: str) -> None:
    record = {"sha": sha, "zaman": f"{datetime.now():%Y-%m-%d %H:%M}"}
    (AUTO / UNAPPROVED_NAME).write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")


def prepare_git(project: Path, sha: str, run=None) -> tuple[str, str | None]:
    """Everything that decides whether a git clone can move to the green commit, done while the bot
    still runs (KUSURLAR S159): (old commit, error or None). The project does not change here.
    Another branch or local changes to tracked files stop it (nothing is overwritten); a failed
    fetch stops it; so does a green commit that is not a fast-forward of HEAD."""

    run = run or globals()["run"]
    old = run(["git", "rev-parse", "HEAD"], cwd=project).stdout.strip()
    branch = run(["git", "branch", "--show-current"], cwd=project).stdout.strip()
    if branch != BRANCH:
        return old, f"proje '{branch or 'ayrık HEAD'}' dalında, {BRANCH} değil; dal değiştirilmedi"
    status = run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=project)
    if status.returncode != 0 or status.stdout.strip():
        return old, "projede yerel değişiklik var (git status); üzerine yazılmadı"
    if run(["git", "fetch", "origin", BRANCH], cwd=project).returncode != 0:
        return old, "git fetch başarısız"
    ancestor = run(["git", "merge-base", "--is-ancestor", "HEAD", sha], cwd=project).returncode
    if ancestor != 0:  # 1: not a descendant of HEAD; other codes: the commit is unknown
        return old, (f"ileri sarılamaz: {sha[:7]}, kurulu {old[:7]} commit'inin devamı değil ya da bulunamadı "
                     f"(git merge-base --is-ancestor {ancestor})")
    return old, None


def fast_forward(project: Path, sha: str, run=None) -> str | None:
    """After prepare_git and the bot's stop: only the move itself, by fast-forward. Error or None;
    untracked files (data, logs) are never touched."""

    run = run or globals()["run"]
    if run(["git", "merge", "--ff-only", sha], cwd=project).returncode != 0:
        return "ileri sarılamadı (git merge --ff-only)"
    return None


def rollback_git(project: Path, old: str, run=None) -> bool:
    run = run or globals()["run"]
    return run(["git", "reset", "--hard", old], cwd=project).returncode == 0  # the tree was clean before the update


def local_changes(project: Path, run) -> list[str] | None:
    """Tracked files that differ from HEAD (git status --porcelain); None when git cannot tell."""

    status = run(["git", "status", "--porcelain", "--untracked-files=no", "--no-renames"], cwd=project)
    if status.returncode != 0:
        return None
    return [line[3:] for line in status.stdout.splitlines() if line.strip()]


def verify_move(project: Path, sha: str, run) -> str | None:
    """S228: HEAD is the target commit and no tracked file differs from it. Logged either way; error or None."""

    head = run(["git", "rev-parse", "HEAD"], cwd=project)
    at = head.stdout.strip() if head.returncode == 0 else "okunamadı"
    changed = local_changes(project, run)
    if at == sha and changed == []:
        log(f"kurulum doğrulandı: HEAD {sha[:7]}, izlenen dosyalar temiz")
        return None
    tree = "git status okunamadı" if changed is None else f"değişik dosya: {', '.join(changed[:3]) or 'yok'}"
    error = f"kurulum doğrulanamadı (beklenen {sha[:7]}, HEAD {at[:7] if head.returncode == 0 else at}; {tree})"
    log(error)
    return error


def move_to(project: Path, old: str, sha: str, run=None) -> str | None:
    """After the bot's stop: the clone moves to `sha`, or stays at `old`; error or None. `git reset --hard` never
    throws away somebody's edit (the owner's condition, KARARLAR 29, 16.12.2026): the trial copy took minutes, so
    the tree is looked at again right before the merge, and after a failed merge only the merge's own remains (files
    the release changes; merkez review 09.12: a checkout stopped halfway by a locked file must not stay) are reset."""

    run = run or globals()["run"]
    changed = local_changes(project, run)
    if changed is None or changed:
        what = ", ".join(changed[:3]) if changed else "git status okunamadı"
        return f"deneme sırasında projede yerel değişiklik oluştu ({what}); birleştirilmedi, sıfırlanmadı"
    error = fast_forward(project, sha, run) or verify_move(project, sha, run)
    if error is None:
        return None
    changed = local_changes(project, run)
    release = run(["git", "diff", "--name-only", "--no-renames", old, sha], cwd=project)
    if changed is None or release.returncode != 0:
        return f"{error}; git durumu okunamadı, sıfırlanmadı, elle bakılmalı"
    foreign = sorted(set(changed) - set(release.stdout.splitlines()))
    if foreign:
        return f"{error}; sürüme ait olmayan yerel değişiklik var ({', '.join(foreign[:3])}), sıfırlanmadı, elle bakılmalı"
    rollback_git(project, old, run)
    return error


def folder_head() -> str:
    """The commit the folder is on; "" when git cannot tell. Never raises."""

    try:
        head = run(["git", "rev-parse", "HEAD"], cwd=PROJECT)
        return head.stdout.strip() if head.returncode == 0 else ""
    except Exception as exc:  # noqa: BLE001
        log(f"HEAD okunamadı: {type(exc).__name__}")
        return ""


def folder_version(head: str) -> str:
    """What is really in the folder, for a message after a rollback that did not work. Never raises."""

    try:
        version = "v" + version_of((PROJECT / "core" / "__init__.py").read_text(encoding="utf-8"))
    except (OSError, ValueError, RuntimeError):
        version = "okunamadı"
    return f"{version} (HEAD {head[:7] or 'okunamadı'})"


def folder_note() -> str:
    """After an error with the bot stopped: a sentence when the folder is not one clean version, or git cannot tell
    (a merge that hung, a reset that failed). Asked after the bot's start and never raises."""

    try:
        clean = local_changes(PROJECT, run) == []
    except Exception as exc:  # noqa: BLE001
        log(f"klasör denetlenemedi: {type(exc).__name__}")
        clean = False
    return "" if clean else " Klasör temiz değil, eski ve yeni dosyalar karışık olabilir; elle bakılmalı."


def robocopy(src: Path, dst: Path, xf: list[str], xd: list[str]) -> None:
    proc = run(["robocopy", str(src), str(dst), "/E", "/NFL", "/NDL", "/NP", "/R:2", "/W:2",
                "/XF", *xf, "/XD", *xd], cwd=HOME)
    if proc.returncode >= 8:  # robocopy: 0-7 success, 8+ failure
        raise RuntimeError(f"robocopy {src} -> {dst} başarısız ({proc.returncode})")


def bot_pattern(project: Path) -> str:
    """The bot's command line: THIS folder's .venv running main.py (04.11.2026: a fixed
    'QuantBIST\\.venv' never matched QuantBIST-yeni, so a running bot looked dead)."""

    import re

    return re.escape(str(project).rstrip("\\/") + "\\.venv") + r"\\.*main\.py"


def bot_processes() -> list[int]:
    """PIDs of the running bot: the venv launcher of main.py (its child, the
    base interpreter, is stopped with it by taskkill /T)."""
    pattern = bot_pattern(PROJECT).replace("'", "''")
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          f"Where-Object {{ $_.CommandLine -match '{pattern}' }} | "
          "ForEach-Object { $_.ProcessId }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    return [int(x) for x in out.split() if x.isdigit()]


BOT_TASK = "QuantBIST Bot"  # Windows task that starts the bot at logon; when present it owns the bot


def bot_task_exists() -> bool:
    return subprocess.run(["schtasks", "/Query", "/TN", BOT_TASK], capture_output=True).returncode == 0


def stop_bot() -> None:
    if bot_task_exists():
        subprocess.run(["schtasks", "/End", "/TN", BOT_TASK], capture_output=True)
        log(f"'{BOT_TASK}' görevi durduruldu")
        time.sleep(3)
    for pid in bot_processes():  # anything the task did not own (or left behind)
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        log(f"bot durduruldu (PID {pid})")
    time.sleep(3)


def start_bot() -> bool:
    """Start the bot (through its Windows task when there is one, so only one
    bot ever runs); True when it is still running after 45 s."""
    import os

    if bot_processes():
        log("bot zaten çalışıyor; ikinci kopya başlatılmadı")
        return True
    if bot_task_exists():
        subprocess.run(["schtasks", "/Run", "/TN", BOT_TASK], capture_output=True)
        log(f"bot '{BOT_TASK}' göreviyle başlatıldı")
    else:
        subprocess.Popen([str(PYTHONW), "main.py"], cwd=PROJECT, env={**os.environ, **ENV},
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(45)
    alive = bool(bot_processes())
    log("bot çalışıyor" if alive else "bot başlamadı / kapandı")
    return alive


HEARTBEAT_STALE = timedelta(minutes=10)  # the bot writes logs/heartbeats.csv every 5 minutes


def last_heartbeat(project: Path) -> datetime | None:
    """The bot's newest heartbeat (logs/heartbeats.csv, "time,pid" lines); None when there is none."""

    try:
        lines = (project / "logs" / "heartbeats.csv").read_text(encoding="utf-8").strip().splitlines()
        beat = datetime.fromisoformat(lines[-1].split(",")[0])
    except (OSError, ValueError, IndexError):
        return None
    return beat if beat.tzinfo else beat.astimezone()


def watch_bot() -> str | None:
    """B-041 (audit 28.11.2026): the hourly updater is also the bot's watchdog. The bot counts as dead only when no
    bot process runs AND its newest heartbeat is older than HEARTBEAT_STALE or missing, so a process query that
    failed once never starts a second bot and a PC waking from sleep keeps its running bot. A dead bot is started
    again (start_bot: through its task, never a second copy). Returns the line for the owner, None when it runs."""

    if bot_processes():
        return None
    beat = last_heartbeat(PROJECT)
    if beat is not None and datetime.now().astimezone() - beat < HEARTBEAT_STALE:
        log(f"bot süreci görünmedi ama son nabız {beat:%H:%M}; bekçi dokunmadı")
        return None
    seen = f"son nabız {beat:%d.%m %H:%M}" if beat else "nabız kaydı yok"
    log(f"bot çalışmıyor ({seen}); bekçi yeniden başlatıyor (B-041)")
    if start_bot():
        return f"BEKÇİ: bot çalışmıyordu ({seen}); görevle yeniden başlatıldı ve çalışıyor."
    return f"BEKÇİ: bot çalışmıyordu ({seen}) ve yeniden başlatılamadı; elle bakılmalı."


def main(argv: list[str]) -> int:
    # one updater at a time (scheduled task and a manual run may overlap); a lock older than
    # 1 h is stale; the lock holds the owner's PID: a lock left by an interrupted run is taken over
    import os

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    AUTO.mkdir(parents=True, exist_ok=True)
    lock = AUTO / "guncelle.lock"
    if lock.exists() and time.time() - lock.stat().st_mtime < 3600:
        owner = (lock.read_text(encoding="utf-8", errors="replace").split() or [""])[0]
        alive = owner.isdigit() and subprocess.run(
            ["tasklist", "/FI", f"PID eq {owner}", "/NH"], capture_output=True, text=True, errors="replace"
        ).stdout.strip().split(" ")[0].lower().startswith("python")
        if alive:
            print("ÖZET: MEŞGUL: başka bir güncelleme sürüyor, bu çalışma atlandı.")
            return 0
        print(f"yarım kalmış kilit bulundu (sahibi {owner or 'bilinmiyor'} çalışmıyor), devralındı")
    lock.write_text(f"{os.getpid()} {datetime.now()}", encoding="utf-8")
    try:
        return _main(argv)
    finally:
        lock.unlink(missing_ok=True)


def _main(argv: list[str]) -> int:
    restart = "--no-restart" not in argv
    stamp = f"{datetime.now():%Y%m%d-%H%M}"
    (AUTO / "logs").mkdir(parents=True, exist_ok=True)
    summary = "bilinmiyor"
    unapproved, failed, stopped = None, None, False
    news = None  # S235: stop flags the owner has not heard of
    code = 1
    try:
        if restart:  # B-041: the watchdog; a manual --no-restart run (and the tests) never starts the bot
            try:
                note = watch_bot()
            except Exception as exc:  # noqa: BLE001 - the watchdog never stops the update
                note = None
                log(f"bekçi çalışamadı: {exc}")
            if note:
                notify(note)
        why = closed_hour(datetime.now())
        if why:
            summary = f"BEKLİYOR: {why}; bir sonraki çalışmada denenecek."
            code = 0
            return code
        why, news = flagged()  # S235: after the watchdog, so a dead bot is started under a flag too
        if why:
            summary = f"BEKLİYOR: {why}; bayrak kalkınca sonraki çalışmada denenecek."
            code = 0
            return code
        installed = version_of((PROJECT / "core" / "__init__.py").read_text(encoding="utf-8"))
        try:
            sha = with_network(latest_green)
        except NoNetwork as exc:
            summary = f"BAĞLANTI YOK: GitHub'a 3,5 dakika boyunca ulaşılamadı ({exc}); v{installed} çalışıyor."
            return code
        except GitHubRefused as exc:
            summary = refused_summary(exc, installed)
            return code
        except GitHubError as exc:  # S160: told once while it lasts, like a refusal (S75)
            summary = github_error_summary(exc, installed)
            return code
        forget_refusal()  # S75: GitHub answered, so a later refusal is news again
        if sha is None:
            summary = f"DURDU: GitHub'da CI'ı yeşil bir sürüm bulunamadı; v{installed} çalışmaya devam ediyor."
            return code
        latest = version_of(fetch(version_url(sha)).decode("utf-8"))
        log(f"kurulu {installed}, GitHub'da CI'ı yeşil son sürüm {latest} ({sha[:7]})")
        if not newer(latest, installed):
            summary = f"GÜNCEL: v{installed} kurulu, yeni sürüm yok."
            code = 0
            return code
        if not gate_approved(sha):  # S140: before the backup, the download and the stop; the bot is never touched
            if told_unapproved(sha):
                summary = (f"ATLANDI: v{latest} ({sha[:7]}) için kapı onayı yok ve bildirildi; onay kaydı ya da yeni bir "
                           f"yeşil commit bekleniyor. v{installed} çalışıyor.")
                code = 0
                return code
            unapproved = sha
            summary = (f"KURULMADI: v{latest} ({sha[:7]}) sürüm kapısından geçmemiş, onay kaydı yok "
                       f"({approval_record()}). v{installed} çalışmaya devam ediyor.")
            return code
        if failed_before(sha):
            summary = (f"ATLANDI: v{latest} ({sha[:7]}) deneme kopyasında daha önce başarısız oldu ve bildirildi; "
                       f"yeni bir yeşil commit bekleniyor. v{installed} çalışıyor.")
            code = 0
            return code
        git = (PROJECT / ".git").exists()
        if git:
            # S159 (08.12.2026: stopped 20:46:47, fetch failed 20:46:58, nothing installed, 6 min 36 s
            # without the bot): branch, clean tree, fetch and the fast-forward check run while the bot runs
            old_head, error = prepare_git(PROJECT, sha)
            if error:
                summary = f"KURULMADI: {error}. v{installed} çalışmaya devam ediyor."
                return code

        if run([str(PYTHON), "-m", "core.backup", "--guncelleme-oncesi"], cwd=PROJECT).returncode != 0:
            summary = f"DURDU: yedek alınamadı, v{latest} kurulmadı."
            return code

        release_dir = HOME / f"QuantBIST_v{latest}"
        zip_path = HOME / f"QuantBIST_v{latest}.zip"
        if release_dir.exists():
            shutil.rmtree(release_dir)
        zip_path.write_bytes(fetch(zip_url(sha)))
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(release_dir)
        src = next(p for p in release_dir.iterdir() if p.is_dir())
        if version_of((src / "core" / "__init__.py").read_text(encoding="utf-8")) != latest:
            summary = "DURDU: indirilen zip beklenen sürüm değil; sonra tekrar denenecek."
            return code
        log(f"indirildi: {src} ({sha[:7]})")

        packages_changed = locks_differ(src / "requirements.lock", PROJECT / "requirements.lock")

        stage = Path(tempfile.mkdtemp(prefix="quantbist_stage_"))
        try:
            # the release plus the live data only: local work folders in the project (backups\, qb\,
            # research_workspace\ ...) are not part of the release and must not decide the gate
            robocopy(src, stage, EXCLUDE_FILES, EXCLUDE_DIRS)
            robocopy(PROJECT / "data", stage / "data", [], ["backups"])
            python = PYTHON
            if packages_changed:
                # new package set: test it in a throwaway venv before touching the live one
                log("paket listesi değişmiş; geçici sanal ortam kuruluyor")
                if run(["py", "-3.11", "-m", "venv", str(stage / ".venv")], cwd=stage).returncode != 0:
                    summary = f"KURULMADI: v{latest} için geçici sanal ortam kurulamadı. v{installed} çalışmaya devam ediyor."
                    return code
                python = stage / ".venv" / "Scripts" / "python.exe"
                pip = run([str(python), "-m", "pip", "install", "-q", "-r", "requirements.lock"], cwd=stage, timeout=1800)
                if pip.returncode != 0:
                    summary = f"KURULMADI: v{latest} paketleri kurulamadı (pip {pip.returncode}). v{installed} çalışmaya devam ediyor."
                    return code
            ruff = run([str(python), "-m", "ruff", "check", "--no-cache", "."], cwd=stage)
            tests = run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=stage, timeout=1800)
            result = (tests.stdout.strip().splitlines() or ["?"])[-1]
            if ruff.returncode != 0 or tests.returncode != 0:
                names = failed_names(tests.stdout)
                summary = (f"KURULMADI: v{latest} deneme kopyasında başarısız (ruff {ruff.returncode}; {result})"
                           + (f"; başarısız: {names}" if names else "")
                           + f"; bu commit yeniden denenmeyecek. v{installed} çalışmaya devam ediyor.")
                failed = (sha, latest)  # B-061: once the owner is told, the same commit is not tested again
                return code
            log(f"deneme kopyası: {result}")
        finally:
            shutil.rmtree(stage, ignore_errors=True)

        # S140: the trial copy takes minutes; a run that began late must not stop the bot in the session
        why = closed_hour(datetime.now(), start=False) or closed_hour(datetime.now() + INSTALL_TIME, start=False)
        if why:
            summary = f"BEKLİYOR: v{latest} deneme kopyasından geçti ama {why}; sonraki uygun çalışmada kurulacak."
            code = 0
            return code
        why, news = flagged()  # S235: a flag set during the trial copy; the live packages are not touched either
        if why:
            summary = f"BEKLİYOR: v{latest} deneme kopyasından geçti ama {why}; bayrak kalkınca kurulacak."
            code = 0
            return code

        if packages_changed:
            pip = run([str(PYTHON), "-m", "pip", "install", "-q", "-r", str(src / "requirements.lock")], cwd=PROJECT, timeout=1800)
            if pip.returncode != 0:
                summary = f"KURULMADI: canlı ortamda paket kurulumu başarısız (pip {pip.returncode}). v{installed} çalışmaya devam ediyor."
                return code
            result += "; paketler güncellendi"

        snapshot = HOME / f"QuantBIST_onceki_v{installed}_{stamp}"
        robocopy(PROJECT, snapshot, [".env"], SNAPSHOT_EXCLUDE_DIRS)

        why, news = flagged()  # S235: the last look; from the stop on the run always finishes, so the bot never stays closed
        if why:
            summary = (f"BEKLİYOR: v{latest} kurulmak üzereydi ama {why}; bayrak kalkınca kurulacak."
                       + (" Canlı ortamda paketler güncellendi." if packages_changed else ""))
            code = 0
            return code
        if restart:
            stopped = True  # from here on every way out starts the bot again, an unexpected error too
            stop_bot()  # S159: only now; the install is certain and the commit is already fetched
        if git:
            error = move_to(PROJECT, old_head, sha)
            if error:  # checked before the stop, so rare: the old version is started again
                runs = not restart or start_bot()
                there = version_of((PROJECT / "core" / "__init__.py").read_text(encoding="utf-8"))
                note = folder_note()
                summary = f"KURULMADI: {error}. " + (
                    f"Klasörde v{there} var, {CLOSED}" if not runs else
                    f"v{installed} çalışmaya devam ediyor." if there == installed and not note else
                    f"Klasörde v{there} var{', bot onunla başlatıldı' if restart else ''}.") + note  # not (fully) reset
                return code
        else:
            robocopy(src, PROJECT, EXCLUDE_FILES, EXCLUDE_DIRS)
        now = version_of((PROJECT / "core" / "__init__.py").read_text(encoding="utf-8"))
        if restart:
            # the bot task restarts the bot by itself, possibly mid-copy: stop it once more so
            # whatever runs from here on was started from the new files
            stop_bot()

        if restart and not start_bot():
            log("geri alınıyor")
            stop_bot()
            try:
                if git:
                    undone = rollback_git(PROJECT, old_head)
                else:
                    robocopy(snapshot, PROJECT, [], [])
                    undone = True
            except Exception as exc:  # noqa: BLE001 - the bot is started whatever is in the folder
                undone = False
                log(f"geri alma başarısız: {type(exc).__name__}: {exc}")
            stop_bot()
            ok = start_bot()
            head = folder_head() if git else ""  # after the start: git may hang
            if undone and (not git or head == old_head):
                summary = (f"GERİ ALINDI: v{latest} kuruldu ama bot açılmadı; v{installed} geri yüklendi"
                           f"{' ve bot çalışıyor' if ok else ', BOT KAPALI — müdahale gerekiyor'}.")
            else:
                summary = (f"GERİ ALINAMADI: v{latest} kuruldu ama bot açılmadı; v{installed} sürümüne dönüş başarısız ya "
                           f"da doğrulanamadı. Klasördeki sürüm: {folder_version(head)}; elle bakılmalı. "
                           + ("Bot yeniden başlatıldı." if ok else CLOSED) + folder_note())
            if packages_changed:  # nothing puts the old packages back
                summary += f" Canlı ortamda v{latest} paketleri kaldı."
            return code

        summary = f"KURULDU: v{installed} → v{now}. {result}; ruff temiz" + ("; bot yeniden başlatıldı." if restart else ".")
        code = 0
        return code
    except Exception as exc:  # noqa: BLE001 - reported, never silent
        summary = f"HATA: {type(exc).__name__}: {exc}"
        log(summary)
        if stopped:
            try:
                runs = start_bot()
            except Exception as again:  # noqa: BLE001 - the first error is the one that is told
                runs = False
                log(f"bot başlatılamadı: {type(again).__name__}: {again}")
            summary += ". " + ("Bot yeniden başlatıldı." if runs else CLOSED) + folder_note()
        return 1
    finally:
        kind = refusal_kind(summary)
        repeat = kind is not None and told_refusal() == kind  # S75: the same refusal is told once while it lasts
        if repeat:
            log(f"{kind} sürüyor ve sahibe daha önce bildirildi; Telegram'a yeniden gönderilmedi (S75)")
        log(summary)  # the last line: the status tools read it there
        log_file, end = AUTO / "logs" / f"guncelle_{stamp}.log", len(LOG)
        try:
            log_file.write_text("\n".join(LOG) + "\n", encoding="utf-8")
        except OSError as exc:  # a full disk: the owner must still hear the result
            print(f"günlük yazılamadı: {exc}")
        print("ÖZET: " + summary)
        sent = (should_notify(summary) or news) and not repeat and notify(summary)
        if len(LOG) > end:  # S228: the lost notice goes into the same file, above the summary
            LOG[:] = [*LOG[:end - 1], *LOG[end:], LOG[end - 1]]
            try:
                log_file.write_text("\n".join(LOG) + "\n", encoding="utf-8")
            except OSError as exc:
                print(f"günlüğe yazılamadı: {exc}")
        if sent and (kind or unapproved or failed or news):
            try:
                if news:
                    remember_flags(news)
                elif kind:
                    remember_refusal(kind)
                elif unapproved:
                    remember_unapproved(unapproved)
                else:
                    remember_failed(*failed)
            except OSError as exc:
                print(f"bildirim kaydı yazılamadı ({exc}); bir sonraki çalışma yeniden bildirir.")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
