"""
QuantBIST
Handler Registry
"""

from __future__ import annotations

import time

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot.analysis import (
    analyze,
    fundamentals_cmd,
    levels_cmd,
    long_cmd,
    long_list_cmd,
    market_cmd,
    scenario_cmd,
    scorecard_cmd,
    table_cmd,
    top,
    upper_cmd,
)
from bot.commands_risk import risk
from bot.control import otonom_resume_cmd, otonom_stop_cmd, panic_cmd, resume_cmd
from bot.documents import document_handler
from bot.portfolio import (
    alerts,
    calendar,
    health,
    paper,
    portfolio,
    rebalance,
    report,
    trade,
    weekly_now,
)
from bot.reports import (
    delete_screen,
    list_screens,
    performance,
    price_alarm,
    resend,
    save_screen,
    screen_button,
    screen_cmd,
    screen_explain,
    screen_fields,
    screen_more,
    screen_subscriptions,
    screen_templates,
    screen_virtual,
    signal_button,
    status,
    stress_test,
    subscribe_screen,
    summary,
    unsubscribe_screen,
    yearly,
)
from bot.start import start
from bot.watchlist import (
    watchadd,
    watchlist,
    watchremove,
    watchscan,
)
from core.infrastructure.exceptions import PersonalFileError
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)
_conflict_reported_at: float | None = None  # a second bot with the same token: once per CONFLICT_REPORT_EVERY
CONFLICT_REPORT_EVERY = 600  # seconds (S195: once per run hid whether it lasted or came back)
_network_reported_at: float | None = None  # a polling outage is reported once per NETWORK_REPORT_EVERY
NETWORK_REPORT_EVERY = 600  # seconds; a job's failure is never held back by it (B-060)

COMMANDS = (
    ("start", start),
    ("help", start),
    ("summary", summary),
    ("top", top),
    ("analyze", analyze),
    ("seviye", levels_cmd),
    ("karne", scorecard_cmd),
    ("tablo", table_cmd),
    ("uzun", long_cmd),
    ("uzun_ust", upper_cmd),
    ("uzun_liste", long_list_cmd),
    ("piyasa", market_cmd),
    ("senaryo", scenario_cmd),
    ("risk", risk),
    ("temel", fundamentals_cmd),
    ("watchadd", watchadd),
    ("watchremove", watchremove),
    ("watchlist", watchlist),
    ("watchscan", watchscan),
    ("portfolio", portfolio),
    ("saglik", health),
    ("denge", rebalance),
    ("takvim", calendar),
    ("ozet", weekly_now),
    ("trade", trade),
    ("paper", paper),
    ("alerts", alerts),
    ("report", report),
    ("performans", performance),
    ("durum", status),
    ("panik", panic_cmd),
    ("devam", resume_cmd),
    ("otonom_dur", otonom_stop_cmd),
    ("otonom_devam", otonom_resume_cmd),
    ("rapor_tekrar", resend),
    ("yil", yearly),
    ("stres", stress_test),
    ("alarm", price_alarm),
    ("tara", screen_cmd),
    ("tara_kaydet", save_screen),
    ("tara_liste", list_screens),
    ("tara_sil", delete_screen),
    ("tara_abone", subscribe_screen),
    ("tara_abonelikler", screen_subscriptions),
    ("tara_abone_iptal", unsubscribe_screen),
    ("tara_sanal", screen_virtual),
    ("tara_alanlar", screen_fields),
    ("tara_aciklama", screen_explain),
    ("tara_devam", screen_more),
    ("tara_sablonlar", screen_templates),
)

# Telegram's "Menu" list (set when the bot starts); /help is the same as /start
MENU = (
    ("start", "komutlar ve düğmeler"),
    ("durum", "sistem özeti; ayrıntı için /durum tum"),
    ("panik", "acil durdurma: bekleyen sinyalleri iptal et, açık pozisyonları son kapanıştan kapat, sistemi kilitle"),
    ("devam", "panik kilidini kaldır"),
    ("summary", "portföy ve piyasa özeti"),
    ("portfolio", "pozisyonlar ve kâr/zarar"),
    ("saglik", "portföy sağlık raporu: dağılım, yoğunlaşma, korelasyon, reel ve dolar bazında getiri"),
    ("denge", "hedef ağırlığa dönmek için gereken işlem hesabı: /denge THYAO=30 ASELS=20 (öneri değil)"),
    ("takvim", "temettü ve şirket olayları takvimi (elle girilen): /takvim ekle THYAO 05.12.2026 temettü"),
    ("ozet", "haftalık işletme özeti şimdi (sürüm, SLO, tatbikat); pazar 18:00'de kendiliğinden gelir"),
    ("alerts", "açık risk uyarıları"),
    ("performans", "canlı ölçüm ve sanal hesap"),
    ("rapor_tekrar", "kayıtlı günlük raporu yeniden gönder"),
    ("report", "günlük raporu şimdi üret"),
    ("yil", "yıllık döküm: satışlar, temettü, komisyon"),
    ("stres", "pozisyonlar en kötü geçmiş düşüşlerde ve kur şoklarında ne kaybederdi"),
    ("alarm", "kapanış alarmı: /alarm THYAO altında 240"),
    ("tara", "göstergeyle filtre: /tara rsi<30 ema20>ema50 · /tara ai: teknik tetik + AI onayı"),
    ("tara_kaydet", "taramayı kaydet: /tara_kaydet AD koşullar"),
    ("tara_liste", "kayıtlı taramalar"),
    ("tara_sil", "kayıtlı taramayı sil: /tara_sil AD"),
    ("tara_abone", "her akşam yalnız değişiklikleri gönder: /tara_abone AD"),
    ("tara_abonelikler", "tarama abonelikleri"),
    ("tara_abone_iptal", "aboneliği bitir: /tara_abone_iptal AD"),
    ("tara_sanal", "taramayı ölçüm amaçlı sanal kitapta işlet (varsayılan kapalı)"),
    ("tara_alanlar", "tarama alanları ve birimleri"),
    ("tara_aciklama", "bir hissede koşulların değeri: /tara_aciklama THYAO rsi<30"),
    ("tara_devam", "son taramanın sonraki 15 satırı"),
    ("tara_sablonlar", "hazır tarama şablonları (TradingView taramalarından)"),
    ("top", "teknik skoru en yüksek hisseler (tahmin gücü yok)"),
    ("analyze", "tek hisse: /analyze THYAO"),
    ("seviye", "destek/direnç seviyeleri: /seviye THYAO (öneri değil)"),
    ("karne", "12 göstergeli teknik karne, 100 puan: /karne THYAO (öneri değil)"),
    ("tablo", "RSI, fiyat/EMA, hacim ve mum tablosu: /tablo, /tablo AD, /tablo THYAO GARAN"),
    ("uzun", "6-12 ay modeli: teknik puan ve ayrı giriş kararı: /uzun THYAO [üst alım fiyatı]"),
    ("uzun_ust", "üst alım fiyatını kaydet: /uzun_ust THYAO 250, /uzun_ust THYAO sil, /uzun_ust"),
    ("uzun_liste", "6-12 ay modeli BIST 100 sıralaması: /uzun_liste, /uzun_liste 25 (öneri değil)"),
    ("piyasa", "piyasa rejimi, genişlik, sektörler (etiket, sinyal değil)"),
    ("senaryo", "senaryo hesabı: /senaryo THYAO (giriş, geçersizlik, hedef, R; öneri değil)"),
    ("risk", "risk bütçesi: /risk, /risk ekle THYAO 100, /risk denge (öneri değil)"),
    ("temel", "temel puanlar: /temel THYAO (Piotroski, Altman, Beneish; veri gelince)"),
    ("watchlist", "takip listesi"),
    ("watchadd", "listeye ekle: /watchadd EREGL"),
    ("watchremove", "listeden çıkar"),
    ("watchscan", "takip listesini tara"),
    ("trade", "gerçekleşmiş işlemi deftere yaz"),
    ("paper", "sanal emir"),
    ("otonom_dur", "otonom geliştirmeyi durdur: birleştirme, kurulum, silme yok; bot çalışır"),
    ("otonom_devam", "otonom geliştirmeyi yeniden aç (frenleri de kaldırır)"),
)


async def on_error(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Log the failure and tell the user something went wrong."""

    from telegram.error import BadRequest, Conflict, NetworkError

    job = getattr(context, "job", None)
    # A command's reply Telegram refused (BadRequest is a NetworkError subclass) is not an outage: it goes
    # to the error path below. A stale button press or an unchanged edit is no lost message.
    # Without an update it is the polling itself, not a reply: throttled below like any outage.
    refused_reply = job is None and isinstance(update, Update) and isinstance(context.error, BadRequest) and not any(
        harmless in str(context.error).lower()
        for harmless in ("message is not modified", "query is too old", "query_id_invalid"))
    if isinstance(context.error, NetworkError) and not isinstance(context.error, Conflict) and not refused_reply:
        if job is not None:
            # B-060 (audit 28.11.2026): a job's message that did not go is lost, nothing runs the job again, and the
            # 10-minute limit below hid the second one (22-24.11). Every one is a line with the job's name, a WARNING.
            # A BadRequest (a NetworkError subclass in python-telegram-bot) is Telegram refusing the message itself,
            # which trying again never fixes: an ERROR like Forbidden and RetryAfter (S68), as the release gate and
            # the end-of-day check only see ERROR lines.
            # Merkez 11.12 (Z59): "Message is not modified" only says an edit changed nothing; nothing was lost.
            refused = isinstance(context.error, BadRequest) and "message is not modified" not in str(
                context.error).lower()
            log = logger.error if refused else logger.warning
            log("Telegram'a mesaj gönderilemedi: %s (%s: %s)", job.name, type(context.error).__name__,
                context.error)
            return
        # 10.11.2026: the internet was down for an hour and polling logged an ERROR traceback every 30 s.
        # An outage is not a code error: one WARNING without a traceback, again only after a quiet period.
        global _network_reported_at
        now = time.monotonic()
        if _network_reported_at is None or now - _network_reported_at >= NETWORK_REPORT_EVERY:
            _network_reported_at = now
            logger.warning("Telegram'a ulaşılamıyor (ağ): %s; bot bağlantıyı yeniden deniyor.", context.error)
        return

    if isinstance(context.error, Conflict):
        # another process polls with the same token; Telegram repeats this every few seconds
        global _conflict_reported_at
        now = time.monotonic()
        if _conflict_reported_at is None or now - _conflict_reported_at >= CONFLICT_REPORT_EVERY:
            _conflict_reported_at = now
            logger.error(
                "Bu token ile aynı anda iki bot çalışıyor; Telegram ikincisini reddediyor. "
                "Yalnız biri açık kalsın: elle açılan 'python main.py' penceresini kapatın, "
                "botu 'QuantBIST Bot' görevi başlatsın."
            )
        return

    logger.error(
        "Telegram handler failed (iş: %s)." % job.name if job is not None else "Telegram handler failed.",  # S68
        exc_info=context.error,
    )

    if isinstance(update, Update) and update.effective_message:
        if isinstance(context.error, PersonalFileError):
            # a damaged personal file: say which one and what to do
            await update.effective_message.reply_text(f"⚠️ {context.error}")
            return
        if isinstance(context.error, PermissionError):
            # Windows: the file is open in another program (e.g. Excel); nothing was written
            from pathlib import Path

            name = Path(context.error.filename or "dosya").name
            await update.effective_message.reply_text(
                f"⚠️ {name} kilitli: Excel gibi bir programda açık olabilir. İşlem kaydedilmedi; "
                "dosyayı kapatıp komutu yeniden gönderin."
            )
            return
        await update.effective_message.reply_text(
            "⚠️ Bir hata oluştu, ayrıntılar log dosyasında."
        )


def register_handlers(
    app: Application,
    chat_id: int,
    user_id: int = 0,
) -> None:
    """
    Register Telegram handlers.

    Only messages from `chat_id` AND from the Telegram user `user_id` are answered (user ID
    whitelisting; 0 means the chat's own user, as in a private chat chat id = user id); everyone
    else is ignored.
    """

    # UpdateType.MESSAGE: editing a sent command must not run it again (a second /trade entry)
    allowed = (filters.UpdateType.MESSAGE & filters.Chat(chat_id=chat_id)
               & filters.User(user_id=user_id or chat_id))

    from core.market import trust

    for command, callback in COMMANDS:
        if command in trust.DATA_COMMANDS:
            callback = trust.tagged(callback)  # answers built on price data carry the data trust note
        app.add_handler(
            CommandHandler(
                command,
                callback,
                filters=allowed,
            )
        )

    # the /tara buttons; the chat is checked inside (a callback has no message filter)
    app.add_handler(CallbackQueryHandler(screen_button, pattern=r"^tara:"))
    app.add_handler(CallbackQueryHandler(signal_button, pattern=r"^sinyal:"))  # K-67 approval buttons
    # KARARLAR 24 (09.12.2026): the owner's DataStore files. Every new document reaches the handler, which answers
    # only the owner's private chat (the chat id, and USER_ID when set) and logs anything else at INFO without its
    # content. block=False: a slow 20 MB download runs beside the commands (/panik never waits); the documents
    # themselves are taken one after another.
    app.add_handler(MessageHandler(filters.Document.ALL & filters.UpdateType.MESSAGE,
                                   document_handler(chat_id, user_id), block=False))

    app.add_error_handler(on_error)
