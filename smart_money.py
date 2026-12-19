# ========================================
# EARLY HUNTER AI 1.0
# SMART MONEY ENGINE
# ========================================

from security import safe_number


# ========================================
# SETTINGS
# ========================================

MIN_WALLET_TRADES = 30
MIN_WIN_RATE = 60
MIN_ROI = 20

MIN_BUY_USD = 500

MAX_ACTIVITY_AGE_MINUTES = 60

SUPPORTED_CHAINS = {
    "solana",
    "ethereum"
}


# ========================================
# WALLET VALIDATION
# ========================================

def validate_wallet(wallet):

    if not isinstance(wallet, dict):
        return False

    address = wallet.get("address")

    if not isinstance(address, str):
        return False

    if not address.strip():
        return False

    if wallet.get("chain") not in (
        "solana", "ethereum"
    ):
        return False

    if wallet.get("verified_data") is not True:
        return False

    trades = safe_number(
        wallet.get("total_trades")
    )

    win_rate = safe_number(
        wallet.get("win_rate")
    )

    roi = safe_number(
        wallet.get("roi")
    )

    buy_usd = safe_number(
        wallet.get("buy_usd")
    )

    sell_usd = safe_number(
        wallet.get("sell_usd")
    )

    age = safe_number(
        wallet.get("activity_age_minutes")
    )

    values = [
        trades,
        win_rate,
        roi,
        buy_usd,
        sell_usd,
        age
    ]

    if any(value is None for value in values):
        return False

    if trades < 0 or not trades.is_integer():
        return False

    if not 0 <= win_rate <= 100:
        return False

    if buy_usd < 0 or sell_usd < 0:
        return False

    if age < 0:
        return False

    return True


# ========================================
# QUALIFIED WALLET CHECK
# ========================================

def is_smart_wallet(wallet):

    if not validate_wallet(wallet):
        return False

    trades = float(wallet["total_trades"])
    win_rate = float(wallet["win_rate"])
    roi = float(wallet["roi"])

    if trades < MIN_WALLET_TRADES:
        return False

    if win_rate < MIN_WIN_RATE:
        return False

    if roi < MIN_ROI:
        return False

    return True


# ========================================
# MAIN ANALYSIS
# ========================================

def analyze_smart_money(
    wallets,
    chain,
    token_address
):

    empty_result = {
        "smart_money_score": None,
        "data_available": False,
        "qualified_wallets": 0,
        "buying_wallets": 0,
        "total_buy_usd": 0,
        "total_sell_usd": 0,
        "net_flow_usd": 0,
        "average_win_rate": None,
        "average_roi": None,
        "signal": "NO VERIFIED DATA",
        "warnings": []
    }

    if not isinstance(wallets, list):
        return empty_result

    if chain not in ("solana", "ethereum"):
        return empty_result

    if not isinstance(token_address, str):
        return empty_result

    token_address = token_address.strip()

    if not token_address:
        return empty_result

    if chain == "ethereum":
        token_address = token_address.lower()

    qualified = []
    seen_addresses = set()
    warnings = []

    valid_records = 0

    # FILTER WALLET DATA

    for wallet in wallets:

        if not validate_wallet(wallet):
            continue

        if wallet.get("chain") != chain:
            continue

        wallet_token = wallet.get(
            "token_address"
        )

        if not isinstance(wallet_token, str):
            continue

        wallet_token = wallet_token.strip()

        address = wallet["address"].strip()

        if chain == "ethereum":
            wallet_token = wallet_token.lower()
            address = address.lower()

        if wallet_token != token_address:
            continue

        age = float(
            wallet["activity_age_minutes"]
        )

        if age > MAX_ACTIVITY_AGE_MINUTES:
            continue

        if address in seen_addresses:

            if "Duplicate wallet data" not in warnings:
                warnings.append(
                    "Duplicate wallet data"
                )

            continue

        seen_addresses.add(address)

        valid_records += 1

        if not is_smart_wallet(wallet):
            continue

        qualified.append(wallet)

    if valid_records == 0:
        return empty_result

    if not qualified:

        return {
            **empty_result,
            "smart_money_score": 0,
            "data_available": True,
            "signal": "NO QUALIFIED WALLETS",
            "warnings": warnings
        }

    # ====================================
    # CALCULATE METRICS
    # ====================================

    count = len(qualified)

    total_buy = sum(
        float(w["buy_usd"])
        for w in qualified
    )

    total_sell = sum(
        float(w["sell_usd"])
        for w in qualified
    )

    net_flow = total_buy - total_sell

    average_win_rate = sum(
        float(w["win_rate"])
        for w in qualified
    ) / count

    average_roi = sum(
        float(w["roi"])
        for w in qualified
    ) / count

    buying_wallets = [

        w for w in qualified

        if float(w["buy_usd"]) >= MIN_BUY_USD

        and float(w["buy_usd"])
        > float(w["sell_usd"])

    ]

    buyer_count = len(buying_wallets)

    # ====================================
    # SCORING
    # ====================================

    score = 0

    # HISTORICAL WIN RATE
    # MAX 25 POINTS

    if average_win_rate >= 80:
        score += 25

    elif average_win_rate >= 70:
        score += 20

    elif average_win_rate >= 65:
        score += 15

    elif average_win_rate >= 60:
        score += 10

    # HISTORICAL ROI
    # MAX 20 POINTS

    if average_roi >= 200:
        score += 20

    elif average_roi >= 100:
        score += 15

    elif average_roi >= 50:
        score += 10

    elif average_roi >= 20:
        score += 5

    # BUYING WALLETS
    # MAX 20 POINTS

    if buyer_count >= 10:
        score += 20

    elif buyer_count >= 5:
        score += 15

    elif buyer_count >= 3:
        score += 10

    elif buyer_count >= 1:
        score += 5

    # NET BUYING ACTIVITY
    # MAX 20 POINTS

    if total_buy > 0:

        net_ratio = net_flow / total_buy

        if net_ratio >= 0.80:
            score += 20

        elif net_ratio >= 0.60:
            score += 15

        elif net_ratio >= 0.40:
            score += 10

        elif net_ratio >= 0.20:
            score += 5

    # RECENT BUYING ACTIVITY
    # MAX 15 POINTS

    if buying_wallets:

        average_age = sum(

            float(w["activity_age_minutes"])

            for w in buying_wallets

        ) / buyer_count

        if average_age <= 5:
            score += 15

        elif average_age <= 15:
            score += 10

        elif average_age <= 30:
            score += 5

    # ====================================
    # RISK DETECTION
    # ====================================

    if total_sell > total_buy:

        warnings.append(
            "Smart money selling pressure"
        )

        score = min(score, 25)

    if net_flow <= 0:

        warnings.append(
            "No positive capital flow"
        )

        score = min(score, 20)

    if buyer_count == 0:

        warnings.append(
            "No significant buying wallets"
        )

        score = 0

    elif buyer_count == 1:

        warnings.append(
            "Single wallet concentration"
        )

        score = min(score, 50)

    if "Duplicate wallet data" in warnings:
        score = min(score, 50)

    score = max(0, min(100, score))

    # ====================================
    # SIGNAL CLASSIFICATION
    # ====================================

    if net_flow < 0:

        signal = "DISTRIBUTION"

    elif score >= 85:

        signal = "STRONG ACCUMULATION"

    elif score >= 70:

        signal = "ACCUMULATION"

    elif score >= 50:

        signal = "MODERATE INTEREST"

    elif score >= 30:

        signal = "WEAK INTEREST"

    else:

        signal = "LOW INTEREST"

    # ====================================
    # FINAL RESULT
    # ====================================

    return {

        "smart_money_score": score,

        "data_available": True,

        "qualified_wallets": count,

        "buying_wallets": buyer_count,

        "total_buy_usd":
            round(total_buy, 2),

        "total_sell_usd":
            round(total_sell, 2),

        "net_flow_usd":
            round(net_flow, 2),

        "average_win_rate":
            round(average_win_rate, 2),

        "average_roi":
            round(average_roi, 2),

        "signal": signal,

        "warnings": warnings

    }
