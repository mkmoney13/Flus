# ========================================
# EARLY HUNTER AI 1.0
# STATISTICAL LEARNING ENGINE
# PAPER TRADING ONLY
# ========================================

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from statistics import median
from copy import deepcopy

from risk_manager import safe_decimal


# ========================================
# LEARNING SETTINGS
# ========================================

PAPER_TRADING_ONLY = True

AUTO_APPLY_CHANGES = False

MIN_TRADES_FOR_ANALYSIS = 30

MIN_TRADES_PER_GROUP = 20

MIN_TRADES_FOR_OPTIMIZATION = 100

MIN_VALIDATION_TRADES = 30

MIN_IMPROVEMENT_NOK = Decimal("0.10")

ZERO = Decimal("0")

HUNDRED = Decimal("100")


# ========================================
# HELPER FUNCTIONS
# ========================================

def utc_timestamp():

    return datetime.now(
        timezone.utc
    ).timestamp()


def safe_average(values):

    if not values:
        return ZERO

    return sum(
        values,
        ZERO
    ) / Decimal(len(values))


def percentage(part, total):

    if total == 0:
        return ZERO

    return (

        Decimal(part)

        / Decimal(total)

        * HUNDRED

    )


def display_number(value):

    if value is None:
        return None

    return round(float(value), 4)


# ========================================
# SCORE GROUPS
# ========================================

def score_group(score):

    number = safe_decimal(score)

    if number is None:
        return "UNKNOWN"

    if number < 0 or number > 100:
        return "UNKNOWN"

    if number >= 95:
        return "95-100"

    if number >= 90:
        return "90-94"

    if number >= 85:
        return "85-89"

    if number >= 80:
        return "80-84"

    return "BELOW_80"


# ========================================
# LIQUIDITY GROUPS
# ========================================

def liquidity_group(liquidity):

    amount = safe_decimal(liquidity)

    if amount is None or amount < 0:
        return "UNKNOWN"

    if amount >= 1000000:
        return "1M_PLUS"

    if amount >= 500000:
        return "500K-1M"

    if amount >= 100000:
        return "100K-500K"

    if amount >= 50000:
        return "50K-100K"

    if amount >= 25000:
        return "25K-50K"

    if amount >= 10000:
        return "10K-25K"

    return "BELOW_10K"


# ========================================
# TIME GROUPS - UTC
# ========================================

def time_group(timestamp):

    number = safe_decimal(timestamp)

    if number is None or number <= 0:
        return "UNKNOWN"

    try:

        hour = datetime.fromtimestamp(

            float(number),

            tz=timezone.utc

        ).hour

    except (
        ValueError,
        OverflowError,
        OSError
    ):

        return "UNKNOWN"

    if hour < 6:
        return "00-06 UTC"

    if hour < 12:
        return "06-12 UTC"

    if hour < 18:
        return "12-18 UTC"

    return "18-24 UTC"


# ========================================
# LEARNING ENGINE
# ========================================

class LearningEngine:

    def __init__(self):

        self.trades = {}

        self.recommendations = []

        self.last_analysis = None

        self.mode = "PAPER"

        self.auto_apply = False

    # ====================================
    # REGISTER CLOSED TRADE
    # ====================================

    def register_trade(

        self,

        trade,

        entry_data=None

    ):

        if not PAPER_TRADING_ONLY:
            return False

        if not isinstance(trade, dict):
            return False

        if trade.get("mode") != "PAPER":
            return False

        if trade.get("full_exit") is not True:
            return False

        if trade.get("success") is not True:
            return False

        if trade.get("action") != "SELL":
            return False

        trade_id = trade.get("trade_id")

        if not isinstance(trade_id, str):
            return False

        if not trade_id.strip():
            return False

        if trade_id in self.trades:
            return False

        pnl = safe_decimal(

            trade.get("total_pnl_nok")

        )

        roi = safe_decimal(

            trade.get("roi_percent")

        )

        closed_at = safe_decimal(

            trade.get("timestamp")

        )

        if pnl is None or roi is None:
            return False

        if closed_at is None or closed_at <= 0:
            return False

        if closed_at > Decimal(
            str(utc_timestamp())
        ):

            return False

        if not isinstance(entry_data, dict):

            entry_data = {}

        entry_trade_id = entry_data.get(
            "trade_id"
        )

        if (

            entry_trade_id is not None

            and entry_trade_id != trade_id

        ):

            return False

        token = trade.get("token", "")

        if not isinstance(token, str):
            return False

        chain = token.split(":")[0]

        if chain not in (
            "solana",
            "ethereum"
        ):

            chain = "UNKNOWN"

        hunter_score = safe_decimal(

            entry_data.get("hunter_score")

        )

        liquidity = safe_decimal(

            entry_data.get("liquidity_usd")

        )

        volume = safe_decimal(

            entry_data.get("volume_24h_usd")

        )

        smart_money = safe_decimal(

            entry_data.get("smart_money_score")

        )

        social_score = safe_decimal(

            entry_data.get("social_score")

        )

        holder_score = safe_decimal(

            entry_data.get("holder_score")

        )

        opened_at = safe_decimal(

            entry_data.get("opened_at")

        )

        if opened_at is None:

            opened_at = safe_decimal(

                entry_data.get("timestamp")

            )

        if opened_at is not None:

            if opened_at <= 0 or opened_at > closed_at:

                opened_at = None

        holding_minutes = None

        if opened_at is not None:

            holding_minutes = (

                closed_at - opened_at

            ) / Decimal("60")

        record = {

            "trade_id": trade_id,

            "token": token,

            "symbol": trade.get(
                "symbol",
                "UNKNOWN"
            ),

            "chain": chain,

            "pnl_nok": pnl,

            "roi_percent": roi,

            "hunter_score": hunter_score,

            "score_group": score_group(
                hunter_score
            ),

            "liquidity_usd": liquidity,

            "liquidity_group": liquidity_group(
                liquidity
            ),

            "volume_24h_usd": volume,

            "smart_money_score": smart_money,

            "social_score": social_score,

            "holder_score": holder_score,

            "time_group": time_group(
                opened_at
            ),

            "opened_at": opened_at,

            "closed_at": closed_at,

            "holding_minutes": holding_minutes,

            "exit_reason": str(
                trade.get(
                    "reason",
                    "UNKNOWN"
                )
            ),

            "winner": pnl > ZERO,

            "loser": pnl < ZERO

        }

        self.trades[trade_id] = record

        return True

    # ====================================
    # IMPORT TRADING ENGINE HISTORY
    # ====================================

    def import_history(self, history):

        if not isinstance(history, list):

            return {
                "imported": 0,
                "status": "INVALID_HISTORY"
            }

        entries = {}

        imported = 0

        for event in history:

            if not isinstance(event, dict):
                continue

            trade_id = event.get("trade_id")

            if not isinstance(trade_id, str):
                continue

            if (

                event.get("action") == "BUY"

                and event.get("mode") == "PAPER"

                and event.get("success") is True

            ):

                entries[trade_id] = event

        for event in history:

            if not isinstance(event, dict):
                continue

            trade_id = event.get("trade_id")

            if not isinstance(trade_id, str):
                continue

            if event.get("full_exit") is not True:
                continue

            entry = entries.get(
                trade_id,
                {}
            )

            if self.register_trade(
                event,
                entry
            ):

                imported += 1

        return {

            "imported": imported,

            "total_trades": len(self.trades),

            "status": "COMPLETE"

        }

    # ====================================
    # PERFORMANCE ANALYSIS
    # ====================================

    def calculate_metrics(self, trades):

        trades = list(trades)

        total = len(trades)

        if total == 0:

            return {

                "trades": 0,

                "status": "NO_DATA"

            }

        profits = [

            trade["pnl_nok"]

            for trade in trades

            if trade["pnl_nok"] > ZERO

        ]

        losses = [

            trade["pnl_nok"]

            for trade in trades

            if trade["pnl_nok"] < ZERO

        ]

        pnl_values = [

            trade["pnl_nok"]

            for trade in trades

        ]

        roi_values = [

            trade["roi_percent"]

            for trade in trades

        ]

        gross_profit = sum(
            profits,
            ZERO
        )

        gross_loss = abs(

            sum(losses, ZERO)

        )

        net_profit = gross_profit - gross_loss

        profit_factor = None

        if gross_loss > ZERO:

         
