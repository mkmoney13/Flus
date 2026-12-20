# ========================================
# EARLY HUNTER AI 1.0
# RISK MANAGEMENT ENGINE
# PAPER TRADING ONLY
# ========================================

from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_DOWN
)

from datetime import datetime, timezone


# ========================================
# HARD SAFETY LIMITS
# ========================================

PAPER_TRADING_ONLY = True

STARTING_CAPITAL = Decimal("500")

MAX_TRADE_NOK = Decimal("15")

MAX_POSITION_PERCENT = Decimal("3")

MAX_TOTAL_EXPOSURE = Decimal("45")

MAX_OPEN_POSITIONS = 3

STOP_LOSS_PERCENT = Decimal("15")

MAX_DAILY_LOSS_PERCENT = Decimal("5")

MAX_CONSECUTIVE_LOSSES = 3

COOLDOWN_MINUTES = 60

MAX_DAILY_TRADES = 20

MAX_SLIPPAGE_PERCENT = Decimal("3")

MIN_HUNTER_SCORE = Decimal("85")

MIN_LIQUIDITY_USD = Decimal("10000")

MAX_LIQUIDITY_DROP_PERCENT = Decimal("30")

MAX_DATA_AGE_SECONDS = 60

MIN_TRADE_NOK = Decimal("1")

SUPPORTED_CHAINS = {
    "solana",
    "ethereum"
}


# ========================================
# SAFE NUMBER VALIDATION
# ========================================

def safe_decimal(value):

    if value is None or isinstance(value, bool):
        return None

    try:

        number = Decimal(str(value))

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return None

    if not number.is_finite():
        return None

    if abs(number) > Decimal("1e18"):
        return None

    return number


# ========================================
# INTEGER VALIDATION
# ========================================

def safe_count(value):

    number = safe_decimal(value)

    if number is None:
        return None

    if number < 0:
        return None

    if number != number.to_integral_value():
        return None

    return int(number)


# ========================================
# MONEY ROUNDING
# ========================================

def round_money(value):

    return value.quantize(
        Decimal("0.01"),
        rounding=ROUND_DOWN
    )


# ========================================
# REJECT TRADE
# ========================================

def reject_trade(reasons):

    if isinstance(reasons, str):
        reasons = [reasons]

    return {

        "approved": False,

        "mode": "PAPER",

        "trade_amount_nok": "0.00",

        "stop_loss_percent": None,

        "estimated_stop_loss_nok": None,

        "reasons": reasons

    }


# ========================================
# POSITION SIZE CALCULATION
# ========================================

def calculate_position_size(
    equity,
    available_cash,
    current_exposure
):

    equity = safe_decimal(equity)

    cash = safe_decimal(available_cash)

    exposure = safe_decimal(
        current_exposure
    )

    if any(
        value is None
        for value in [equity, cash, exposure]
    ):

        return Decimal("0.00")

    if equity <= 0 or cash <= 0:
        return Decimal("0.00")

    if exposure < 0:
        return Decimal("0.00")

    percentage_limit = (

        equity

        * MAX_POSITION_PERCENT

        / Decimal("100")

    )

    remaining_exposure = (

        MAX_TOTAL_EXPOSURE - exposure

    )

    amount = min(

        MAX_TRADE_NOK,

        percentage_limit,

        remaining_exposure,

        cash

    )

    if amount < MIN_TRADE_NOK:
        return Decimal("0.00")

    return round_money(amount)


# ========================================
# DAILY LOSS CALCULATION
# ========================================

def calculate_daily_loss(
    day_start_equity,
    current_equity
):

    start = safe_decimal(
        day_start_equity
    )

    current = safe_decimal(
        current_equity
    )

    if start is None or current is None:
        return None

    if start <= 0 or current < 0:
        return None

    loss = max(

        Decimal("0"),

        start - current

    )

    return (

        loss

        / start

        * Decimal("100")

    )


# ========================================
# STOP LOSS CALCULATION
# ========================================

def calculate_stop_loss_price(entry_price):

    price = safe_decimal(entry_price)

    if price is None or price <= 0:
        return None

    return price * (

        Decimal("1")

        - STOP_LOSS_PERCENT

        / Decimal("100")

    )


# ========================================
# STOP LOSS CHECK
# ========================================

def check_stop_loss(
    entry_price,
    current_price
):

    entry = safe_decimal(entry_price)

    current = safe_decimal(current_price)

    if entry is None or current is None:

        return {

            "triggered": None,

            "data_available": False,

            "reason": "Invalid price data"

        }

    if entry <= 0 or current < 0:

        return {

            "triggered": None,

            "data_available": False,

            "reason": "Invalid market price"

        }

    stop_price = calculate_stop_loss_price(
        entry
    )

    change_percent = (

        (current - entry)

        / entry

        * Decimal("100")

    )

    return {

        "triggered": current <= stop_price,

        "data_available": True,

        "stop_price": str(stop_price),

        "change_percent": round(
            float(change_percent),
            4
        )

    }


# ========================================
# COOLDOWN CHECK
# ========================================

def cooldown_active(
    consecutive_losses,
    last_loss_timestamp
):

    losses = safe_count(
        consecutive_losses
    )

    if losses is None:
        return True

    if losses < MAX_CONSECUTIVE_LOSSES:
        return False

    timestamp = safe_decimal(
        last_loss_timestamp
    )

    if timestamp is None or timestamp <= 0:
        return True

    now = Decimal(str(

        datetime.now(
            timezone.utc
        ).timestamp()

    ))

    elapsed_seconds = now - timestamp

    if elapsed_seconds < 0:
        return True

    return elapsed_seconds < (
        COOLDOWN_MINUTES * 60
    )


# ========================================
# MARKET DATA FRESHNESS
# ========================================

def market_data_is_fresh(timestamp):

    timestamp = safe_decimal(timestamp)

    if timestamp is None:
        return False

    now = Decimal(str(

        datetime.now(
            timezone.utc
        ).timestamp()

    ))

    age = now - timestamp

    return (

        Decimal("0")

        <= age

        <= MAX_DATA_AGE_SECONDS

    )


# ========================================
# MAIN RISK EVALUATION
# ========================================

def evaluate_trade(
    account,
    token,
    analysis
):

    if not PAPER_TRADING_ONLY:

        return reject_trade(
            "Live trading is prohibited"
        )

    if not isinstance(account, dict):

        return reject_trade(
            "Missing account data"
        )

    if not isinstance(token, dict):

        return reject_trade(
            "Missing token data"
        )

    if not isinstance(analysis, dict):

        return reject_trade(
            "Missing analysis data"
        )

    reasons = []

    # ====================================
    # TRADING MODE
    # ====================================

    if account.get("mode") != "PAPER":

        return reject_trade(
            "Only paper trading is allowed"
        )

    if account.get("emergency_stop") is not False:

        reasons.append(
            "Emergency stop active or unknown"
        )

    if account.get("trading_enabled") is not True:

        reasons.append(
            "Trading is disabled"
        )

    if account.get("account_verified") is not True:

        reasons.append(
            "Unverified account state"
        )

    if account.get("leverage_enabled") is not False:

        reasons.append(
            "Leverage is prohibited"
        )

    # ====================================
    # ACCOUNT DATA
    # ====================================

    equity = safe_decimal(
        account.get("equity_nok")
    )

    cash = safe_decimal(
        account.get("available_cash_nok")
    )

    exposure = safe_decimal(
        account.get("exposure_nok")
    )

    day_start = safe_decimal(
        account.get("day_start_equity_nok")
    )

    reserved_risk = safe_decimal(
        account.get("reserved_risk_nok")
    )

    daily_trades = safe_count(
        account.get("daily_trades")
    )

    open_positions = safe_count(
        account.get("open_positions")
    )

    consecutive_losses = safe_count(
        account.get("consecutive_losses")
    )

    account_values = [

        equity,

        cash,

        exposure,

        day_start,

        reserved_risk,

        daily_trades,

        open_positions,

        consecutive_losses

    ]

    if any(
        value is None
        for value in account_values
    ):

        return reject_trade(
            "Incomplete account information"
        )

    if min(
        equity,
        cash,
        exposure,
        reserved_risk
    ) < 0 or day_start <= 0:

        return reject_trade(
            "Invalid account balances"
        )

    if abs(
        equity - cash - exposure
    ) > Decimal("0.01"):

        return reject_trade(
            "Inconsistent account balances"
        )

    if open_positions == 0 and exposure > 0:

        return reject_trade(
            "Unexpected open exposure"
        )

    # ====================================
    # DAILY LOSS LIMIT
    # ====================================

    daily_loss = calculate_daily_loss(

        day_start,

        equity

    )

    if daily_loss is None:

        return reject_trade(
            "Unable to calculate daily loss"
        )

    if daily_loss >= MAX_DAILY_LOSS_PERCENT:

        reasons.append(
            "Daily loss limit reached"
        )

    if account.get(
        "daily_loss_locked"
    ) is not False:

                reasons.append(
            "Daily trading is locked"
        )

    # ACCOUNT LIMITS

    if open_positions >= MAX_OPEN_POSITIONS:
        reasons.append("Maximum positions reached")

    if daily_trades >= MAX_DAILY_TRADES:
        reasons.append("Daily trade limit reached")

    if exposure >= MAX_TOTAL_EXPOSURE:
        reasons.append("Maximum exposure reached")

    if cooldown_active(
        consecutive_losses,
        account.get("last_loss_timestamp")
    ):
        reasons.append("Loss cooldown active")

    # TOKEN VALIDATION

    chain = token.get("chain")
    address = token.get("token_address")

    if not isinstance(chain, str) or chain not in SUPPORTED_CHAINS:
        reasons.append("Unsupported blockchain")

    if not isinstance(address, str) or not address.strip():
        reasons.append("Invalid token address")

    if token.get("already_owned") is not False:
        reasons.append("Token already owned or unknown")

    if token.get("pending_order") is not False:
        reasons.append("Pending order or unknown")

    if not market_data_is_fresh(
        token.get("market_timestamp")
    ):
        reasons.append("Expired or missing market data")

    # SECURITY AND SCORING

    score = safe_decimal(
        analysis.get("hunter_score")
    )

    if score is None or not MIN_HUNTER_SCORE <= score <= 100:
        reasons.append("Invalid or insufficient Hunter Score")

    if analysis.get("safe_to_trade") is not True:
        reasons.append("Security approval missing")

    # MARKET VALIDATION

    liquidity = safe_decimal(
        token.get("liquidity_usd")
    )

    liquidity_drop = safe_decimal(
        token.get("liquidity_drop_percent")
    )

    if liquidity is None or liquidity < MIN_LIQUIDITY_USD:
        reasons.append("Insufficient liquidity")

    if (
        liquidity_drop is None
        or liquidity_drop < 0
        or liquidity_drop >= MAX_LIQUIDITY_DROP_PERCENT
    ):
        reasons.append("Liquidity drop unsafe or unknown")

    price = safe_decimal(token.get("price_usd"))
    fx_rate = safe_decimal(token.get("usd_nok"))

    if price is None or price <= 0:
        reasons.append("Invalid token price")

    if fx_rate is None or fx_rate <= 0:
        reasons.append("Invalid currency rate")

    # FEES AND SLIPPAGE

    buy_fee = safe_decimal(token.get("buy_fee_nok"))
    exit_fee = safe_decimal(token.get("exit_fee_nok"))

    slippage = safe_decimal(
        token.get("slippage_percent")
    )

    exit_slippage = safe_decimal(
        token.get("exit_slippage_percent")
    )

    if buy_fee is None or buy_fee < 0:
        reasons.append("Invalid purchase fee")

    if exit_fee is None or exit_fee < 0:
        reasons.append("Invalid exit fee")

    if (
        slippage is None
        or not 0 <= slippage <= MAX_SLIPPAGE_PERCENT
    ):
        reasons.append("Invalid purchase slippage")

    if (
        exit_slippage is None
        or not 0 <= exit_slippage <= MAX_SLIPPAGE_PERCENT
    ):
        reasons.append("Invalid exit slippage")

    if reasons:
        return reject_trade(reasons)

    # POSITION SIZE

    budget = calculate_position_size(
        equity,
        cash,
        exposure
    )

    amount = round_money(budget - buy_fee)

    if amount < MIN_TRADE_NOK:
        return reject_trade("Trade too small after fees")

    if amount + buy_fee > cash:
        return reject_trade("Insufficient available cash")

    if amount + buy_fee > MAX_TRADE_NOK:
        return reject_trade("Maximum trade amount exceeded")

    if exposure + amount > MAX_TOTAL_EXPOSURE:
        return reject_trade("Exposure limit exceeded")

    # ESTIMATED LOSS INCLUDING COSTS

    hundred = Decimal("100")

    estimated_loss = (
        amount * STOP_LOSS_PERCENT / hundred
        + amount * slippage / hundred
        + amount * exit_slippage / hundred
        + buy_fee
        + exit_fee
    )

    daily_budget = (
        day_start * MAX_DAILY_LOSS_PERCENT / hundred
    )

    loss_so_far = max(
        Decimal("0"),
        day_start - equity
    )

    total_risk = (
        loss_so_far
        + reserved_risk
        + estimated_loss
    )

    if total_risk >= daily_budget:
        return reject_trade(
            "Insufficient daily risk budget"
        )

    if estimated_loss >= amount:
        return reject_trade(
            "Trading costs or risk too high"
        )

    # FINAL PAPER TRADING APPROVAL

    return {
        "approved": True,
        "mode": "PAPER",
        "trade_amount_nok": str(amount),
        "stop_loss_percent": str(STOP_LOSS_PERCENT),
        "estimated_stop_loss_nok": str(estimated_loss),
        "reasons": []
    }


# ========================================
# END OF RISK_MANAGER.PY
# EARLY HUNTER AI 1.0
# ========================================
