# ========================================
# EARLY HUNTER AI 1.0
# SECURITY ENGINE
# ========================================

import math

# ========================================
# SECURITY SETTINGS
# ========================================

MIN_LIQUIDITY_USD = 10000
MIN_VOLUME_24H = 5000
MAX_PRICE_DROP_5M = -25
MAX_PRICE_PUMP_5M = 200
MAX_VOLUME_LIQUIDITY_RATIO = 50
MIN_TRANSACTIONS_5M = 10

SUPPORTED_CHAINS = {
    "solana",
    "ethereum"
}


# ========================================
# SAFE NUMBER CONVERSION
# ========================================

def safe_number(value):

    try:
        if isinstance(value, bool):
            return None

        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    except (ValueError, TypeError, OverflowError):
        return None


# ========================================
# SECURITY ANALYSIS
# ========================================

def analyze_security(pair):

    warnings = []
    blockers = []
    score = 100

    if not isinstance(pair, dict):
        return {
            "security_score": 0,
            "market_filter_passed": False,
            "safe_to_trade": False,
            "risk_level": "UNKNOWN",
            "warnings": [],
            "blockers": ["Invalid market data"]
        }

    chain = pair.get("chainId")

    liquidity_data = pair.get("liquidity")
    volume_data = pair.get("volume")
    price_data = pair.get("priceChange")
    txns_data = pair.get("txns")

    if not isinstance(liquidity_data, dict):
        liquidity_data = {}

    if not isinstance(volume_data, dict):
        volume_data = {}

    if not isinstance(price_data, dict):
        price_data = {}

    if not isinstance(txns_data, dict):
        txns_data = {}

    transactions = txns_data.get("m5")

    if not isinstance(transactions, dict):
        transactions = {}

    liquidity = safe_number(
        liquidity_data.get("usd")
    )

    volume = safe_number(
        volume_data.get("h24")
    )

    price_change = safe_number(
        price_data.get("m5")
    )

    buys = safe_number(
        transactions.get("buys")
    )

    sells = safe_number(
        transactions.get("sells")
    )

    # CHAIN CHECK

    if chain not in ("solana", "ethereum"):
        blockers.append("Unsupported blockchain")
        score -= 50

    # LIQUIDITY CHECK

    if liquidity is None:
        blockers.append("Missing liquidity data")
        score -= 40

    elif liquidity < MIN_LIQUIDITY_USD:
        blockers.append("Low liquidity")
        score -= 40

    # VOLUME CHECK

    if volume is None:
        blockers.append("Missing volume data")
        score -= 25

    elif volume < MIN_VOLUME_24H:
        blockers.append("Low trading volume")
        score -= 25

    # PRICE CHECK

    if price_change is None:
        blockers.append("Missing price data")
        score -= 20

    elif price_change <= MAX_PRICE_DROP_5M:
        blockers.append("Rapid price collapse")
        score -= 40

    elif price_change >= MAX_PRICE_PUMP_5M:
        blockers.append("Extreme price pump")
        score -= 30

    # TRANSACTION CHECK

    if (
        buys is None
        or sells is None
        or buys < 0
        or sells < 0
    ):
        blockers.append("Invalid transaction data")
        score -= 30

    else:

        total_transactions = buys + sells

        if total_transactions < MIN_TRANSACTIONS_5M:
            blockers.append("Low transaction activity")
            score -= 20

        if sells == 0:
            blockers.append("No recent sell activity")
            score -= 40

        if sells > buys * 3:
            warnings.append("Heavy selling pressure")
            score -= 20

        if buys > sells * 10 and sells > 0:
            warnings.append("Unusual buy pressure")
            score -= 15

    # VOLUME / LIQUIDITY CHECK

    if (
        liquidity is not None
        and liquidity > 0
        and volume is not None
    ):

        ratio = volume / liquidity

        if ratio > MAX_VOLUME_LIQUIDITY_RATIO:
            warnings.append(
                "Unusual volume/liquidity ratio"
            )
            score -= 25

    # FINAL MARKET SECURITY SCORE

    score = max(0, min(100, score))

    market_filter_passed = (
        score >= 85 and not blockers
    )

    if blockers:
        risk_level = "HIGH"

    elif score >= 85:
        risk_level = "LOWER MARKET RISK"

    elif score >= 65:
        risk_level = "MEDIUM"

    else:
        risk_level = "HIGH"

    # EXTERNAL SECURITY CHECKS
    # NOT CONNECTED YET

    contract_verified = False
    honeypot_check_passed = False
    rugcheck_passed = False

    safe_to_trade = (
        market_filter_passed
        and contract_verified
        and honeypot_check_passed
        and rugcheck_passed
    )

    return {

        "security_score": score,

        "market_filter_passed":
            market_filter_passed,

        "safe_to_trade": safe_to_trade,

        "risk_level": risk_level,

        "contract_verified":
            contract_verified,

        "honeypot_check_passed":
            honeypot_check_passed,

        "rugcheck_passed":
            rugcheck_passed,

        "warnings": warnings,

        "blockers": blockers

    }
