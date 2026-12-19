# ========================================
# EARLY HUNTER AI 1.0
# TELEGRAM CONTROL CENTER
# PAPER TRADING ONLY
# ========================================

import os
import logging
import time

from decimal import Decimal
from functools import wraps
from datetime import datetime, timezone

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

from telegram.constants import ChatType

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)


# ========================================
# SECURITY SETTINGS
# ========================================

PAPER_TRADING_ONLY = True

BOT_NAME = "EARLY HUNTER AI 1.0"

CONFIRMATION_TIMEOUT = 30

logger = logging.getLogger(__name__)


# ========================================
# NUMBER FORMATTING
# ========================================

def money(value):

    try:

        number = Decimal(str(value))

        if not number.is_finite():
            return "Ukjent"

        return f"{number:.2f} kr"

    except Exception:

        return "Ukjent"


def percent(value):

    try:

        number = Decimal(str(value))

        if not number.is_finite():
            return "Ukjent"

        return f"{number:.2f} %"

    except Exception:

        return "Ukjent"


# ========================================
# OWNER AUTHORIZATION
# ========================================

def owner_only(function):

    @wraps(function)

    async def wrapper(
        self,
        update,
        context
    ):

        user = update.effective_user

        chat = update.effective_chat

        authorized = (

            user is not None

            and chat is not None

            and user.id == self.owner_id

            and chat.type == ChatType.PRIVATE

            and chat.id == self.owner_id

        )

        if not authorized:

            if update.callback_query:

                await update.callback_query.answer(
                    "Ingen tilgang.",
                    show_alert=True
                )

            return

        return await function(
            self,
            update,
            context
        )

    return wrapper


# ========================================
# MAIN TELEGRAM CLASS
# ========================================

class HunterTelegramBot:

    def __init__(
        self,
        trading_engine,
        learning_engine,
        scanner_service=None,
        readiness_check=None
    ):

        self.engine = trading_engine

        self.learning = learning_engine

        self.scanner = scanner_service

        self.readiness_check = readiness_check

        self.token = os.getenv(
            "TELEGRAM_BOT_TOKEN"
        )

        owner = os.getenv(
            "TELEGRAM_OWNER_ID"
        )

        if not self.token:

            raise RuntimeError(
                "Missing Telegram bot token"
            )

        if not owner or not owner.isdigit():

            raise RuntimeError(
                "Missing Telegram owner ID"
            )

        self.owner_id = int(owner)

        if self.owner_id <= 0:

            raise RuntimeError(
                "Invalid Telegram owner ID"
            )

        if not PAPER_TRADING_ONLY:

            raise RuntimeError(
                "Paper trading required"
            )

        if self.engine.mode != "PAPER":

            raise RuntimeError(
                "Invalid trading mode"
            )

        self.application = (

            Application.builder()

            .token(self.token)

            .build()

        )

        self.register_handlers()


    # ====================================
    # MAIN KEYBOARD
    # ====================================

    def keyboard(self):

        buttons = [

            [
                "💰 Saldo",
                "📊 Portefølje"
            ],

            [
                "🔍 Scan",
                "💎 Early Gems"
            ],

            [
                "🐋 Whales",
                "🛡 Risiko"
            ],

            [
                "🧠 Learning",
                "📈 Statistikk"
            ],

            [
                "📋 Historikk",
                "📝 Rapport"
            ],

            [
                "▶️ Start",
                "⏸ Pause"
            ],

            [
                "🚨 NØDSTOPP"
            ]

        ]

        return ReplyKeyboardMarkup(

            buttons,

            resize_keyboard=True,

            is_persistent=True

        )


    # ====================================
    # SEND MESSAGE
    # ====================================

    async def send(
        self,
        update,
        text,
        keyboard=True
    ):

        message = update.effective_message

        if message is None:
            return

        await message.reply_text(

            text[:4000],

            reply_markup=(

                self.keyboard()

                if keyboard

                else None

            )

        )


    # ====================================
    # AUTOMATIC NOTIFICATIONS
    # ====================================

    async def notify_owner(self, text):

        if not PAPER_TRADING_ONLY:
            return False

        try:

            await self.application.bot.send_message(

                chat_id=self.owner_id,

                text=str(text)[:4000]

            )

            return True

        except Exception:

            logger.error(
                "Telegram notification failed"
            )

            return False


    # ====================================
    # SYSTEM STATUS
    # ====================================

    def trading_status(self):

        stats = self.engine.statistics()

        if stats["emergency_stop"]:

            return "🚨 NØDSTOPP"

        if stats["daily_loss_locked"]:

            return "🔒 DAGLIG TAPSGRENSE"

        if stats["trading_enabled"]:

            return "🟢 SIMULERING AKTIVERT"

        return "⏸ SIMULERING PAUSET"


    # ====================================
    # MAIN CONTROL PANEL
    # ====================================

    @owner_only
    async def start(self, update, context):

        stats = self.engine.statistics()

        status = self.trading_status()

        learning = self.learning.status()

        text = (

            f"🤖 {BOT_NAME}\n\n"

            "━━━━━━━━━━━━━━━━━\n"

            "🟢 TELEGRAM ONLINE\n"

            "🧪 PAPER TRADING\n"

            f"{status}\n"

            "━━━━━━━━━━━━━━━━━\n\n"

            f"💰 Startkapital: "
            f"{money(stats['starting_capital_nok'])}\n"

            f"💵 Tilgjengelig: "
            f"{money(stats['cash_nok'])}\n"

            f"📊 Portefølje: "
            f"{money(stats['portfolio_value_nok'])}\n\n"

            f"📈 Resultat: "
            f"{money(stats['total_profit_nok'])}\n"

            f"🎯 Avkastning: "
            f"{percent(stats['total_roi_percent'])}\n\n"

            f"📦 Posisjoner: "
            f"{stats['open_positions']}/3\n"

            f"🧠 Registrerte handler: "
            f"{learning['registered_trades']}\n\n"

            "Velg en funksjon i menyen."

        )

        await self.send(update, text)


    # ====================================
    # BALANCE
    # ====================================

    @owner_only
    async def balance(self, update, context):

        stats = self.engine.statistics()

        text = (

            "💰 VIRTUELL LOMMEBOK\n\n"

            "━━━━━━━━━━━━━━━━━\n\n"

            f"Startkapital:\n"
            f"{money(stats['starting_capital_nok'])}\n\n"

            f"Tilgjengelig kapital:\n"
            f"{money(stats['cash_nok'])}\n\n"

            f"Investert markedsverdi:\n"
            f"{money(stats['exposure_nok'])}\n\n"

            f"Samlet portefølje:\n"
            f"{money(stats['portfolio_value_nok'])}\n\n"

            f"Resultat:\n"
            f"{money(stats['total_profit_nok'])}\n\n"

            f"Avkastning:\n"
            f"{percent(stats['total_roi_percent'])}\n\n"

            "🧪 Kun virtuelle penger"

        )

        if not stats["prices_fresh"]:

            text += (
                "\n\n⚠️ Markedspriser er utdaterte."
            )

        await self.send(update, text)


    # ====================================
    # OPEN POSITIONS
    # ====================================

    @owner_only
    async def portfolio(self, update, context):

        from copy import deepcopy

        with self.engine.lock:

            positions = deepcopy(
                self.engine.positions
            )

        if not positions:

            await self.send(

                update,

                "📊 PORTEFØLJE\n\n"
                "Ingen åpne posisjoner."

            )

            return

        text = (

            "📊 ÅPNE POSISJONER\n\n"

            "━━━━━━━━━━━━━━━━━\n"

        )

        for position in positions.values():

            entry = position["entry_price_nok"]

            current = position["current_price_nok"]

            change = (

                (current - entry)

                / entry

                * Decimal("100")

            )

            value = (

                position["amount"]

                * current

            )

            symbol = str(
                position["symbol"]
            )[:30]

            text += (

                f"\n🪙 {symbol}\n"

                f"⛓ {position['chain']}\n"

                f"💰 Verdi: {money(value)}\n"

                f"📈 Kursendring: {percent(change)}\n"

                f"🎯 Score: "
                f"{position['hunter_score']}/100\n"

                f"TP1: {'✅' if position['tp1'] else '⏳'}\n"

                f"TP2: {'✅' if position['tp2'] else '⏳'}\n"

                f"TP3: {'✅' if position['tp3'] else '⏳'}\n"

                "━━━━━━━━━━━━━━━━━\n"

            )

        if not self.engine.prices_are_fresh():

