# ========================================
# EARLY HUNTER AI 1.0
# INTELLIGENT SCORING ENGINE
# ========================================

from security import analyze_security, safe_number


# ========================================
# SCORE SETTINGS
# ========================================

MIN_HUNTER_SCORE = 85

MAX_SMART_MONEY = 25
MAX_MOMENTUM = 20
MAX_SECURITY = 20
MAX_HOLDERS = 15
MAX_SOCIAL = 10
MAX_LIQUIDITY = 10


# ========================================
# DATA VALIDATION
# ========================================

def get_metric(pair, category, period):

    data = pair.get(category)

    if not isinstance(data, dict):
        return None

    return safe_number(data.get(period))


def external_score(value, maximum):

    value = safe_number(value)

    if value is None:
        return None

    if value < 0 or value > 100:
        return None

    return round(
        (value / 100) * maximum,
        2
    )


# ========================================
# LIQUIDITY ANALYSIS
# ========================================

def liquidity_score(pair):

    liquidity = get_metric(
        pair, "liquidity", "usd"
    )

    if liquidity is None:
        return 0

    if liquidity >= 200000:
        return 10

    if liquidity >= 100000:
        return 8

    if liquidity >= 50000:
        return 6

    if liquidity >= 25000:
        return 4

    if liquidity >= 10000:
        return 2

    return 0


# ========================================
# MOMENTUM ANALYSIS
# ========================================

def momentum_score(pair):

    score = 0

    volume = get_metric(
        pair, "volume", "h24"
    )

    price_change = get_metric(
        pair, "priceChange", "m5"
    )

    transactions = pair.get("txns")

    if not isinstance(transactions, dict):
        transactions = {}

    recent = transactions.get("m5")

    if not isinstance(recent, dict):
        recent = {}

    buys = safe_number(
        recent.get("buys")
    )

    sells = safe_number(
        recent.get("sells")
    )

    # VOLUME - MAX 8 POINTS

    if volume is not None:

        if volume >= 500000:
            score += 8

        elif volume >= 200000:
            score += 6

        elif volume >= 50000:
            score += 4

        elif volume >= 10000:
            score += 2

    # PRICE MOMENTUM - MAX 6 POINTS

    if price_change is not None:

        if 5 <= price_change <= 30:
            score += 6

        elif 2 <= price_change < 5:
            score += 4

        elif 30 < price_change <= 60:
            score += 3

        elif 0 < price_change < 2:
            score += 2

    # BUY PRESSURE - MAX 6 POINTS

    if (
        buys is not None
        and sells is not None
        and buys >= 0
        and sells > 0
        and buys + sells >= 10
    ):

        ratio = buys / sells

        if 1.5 <= ratio <= 4:
            score += 6

        elif 1.2 <= ratio < 1.5:
            score += 4

        elif 4 < ratio <= 6:
            score += 2

    return min(score, MAX_MOMENTUM)


# ========================================
# SECURITY SCORE
# ========================================

def security_score(security_result):

    score = safe_number(
        security_result.get("security_score")
    )

    if score is None:
        return 0

    score = max(0, min(100, score))

    return round(
        (score / 100) * MAX_SECURITY,
        2
    )


# ========================================
# TOKEN CLASSIFICATION
# ========================================

def classify_score(score):

    if score >= 95:
        return "TOP PRIORITY"

    if score >= 90:
        return "STRONG CANDIDATE"

    if score >= 85:
        return "BUY CANDIDATE"

    if score >= 75:
        return "WATCHLIST"

    if score >= 60:
        return "WAIT"

    return "IGNORE"


# ========================================
# MAIN HUNTER SCORE ENGINE
# ========================================

def calculate_hunter_score(
    pair,
    smart_money=None,
    holders=None,
    social=None
):

    if not isinstance(pair, dict):
        pair = {}

    security = analyze_security(pair)

    liquidity = liquidity_score(pair)

    momentum = momentum_score(pair)

    security_points = security_score(
        security
    )

    smart_money_points = external_score(
        smart_money,
        MAX_SMART_MONEY
    )

    holder_points = external_score(
        holders,
        MAX_HOLDERS
    )

    social_points = external_score(
        social,
        MAX_SOCIAL
    )

    # CHECK MISSING DATA

    missing_data = []

    if smart_money_points is None:
        missing_data.append("Smart Money")

    if holder_points is None:
        missing_data.append("Holder Analysis")

    if social_points is None:
        missing_data.append("Social Analysis")

    # SCORE BREAKDOWN

    breakdown = {

        "smart_money":
            smart_money_points,

        "momentum":
            momentum,

        "security":
            security_points,

        "holders":
            holder_points,

        "social":
            social_points,

        "liquidity":
            liquidity

    }

    # TOTAL SCORE

    total_score = round(
        sum(
            value
            for value in breakdown.values()
            if value is not None
        ),
        2
    )

    total_score = min(
        100,
        max(0, total_score)
    )

    # DATA COMPLETENESS

    data_complete = (
        len(missing_data) == 0
    )

    # FINAL DECISION

    if not security.get(
        "market_filter_passed", False
    ):

        decision = "BLOCKED"

    elif not data_complete:

        decision = "INCOMPLETE DATA"

    elif not security.get(
        "safe_to_trade", False
    ):

        decision = "SECURITY PENDING"

    else:

        decision = classify_score(
            total_score
        )

    # PAPER TRADE ELIGIBILITY

    eligible_for_paper_trade = (

        total_score >= MIN_HUNTER_SCORE

        and data_complete

        and security.get(
            "market_filter_passed", False
        )

        and security.get(
            "safe_to_trade", False
        )

    )

    # FINAL RESULT

    return {

        "hunter_score":
            total_score,

        "max_score":
            100,

        "decision":
            decision,

        "eligible_for_paper_trade":
            eligible_for_paper_trade,

        "live_trade_allowed":
            False,

        "data_complete":
            data_complete,

        "missing_data":
            missing_data,

        "breakdown":
            breakdown,

        "security":
            security

    }
