# ========================================
# EARLY HUNTER AI 1.0
# SOCIAL HYPE ENGINE
# ========================================

import math


# ========================================
# SETTINGS
# ========================================

MIN_UNIQUE_USERS = 20

MAX_BOT_PERCENT = 40

MAX_DUPLICATE_PERCENT = 60

MIN_SOCIAL_SCORE = 60

MIN_BASELINE_MENTIONS = 10

SUPPORTED_CHAINS = {
    "solana",
    "ethereum"
}


# ========================================
# NUMBER VALIDATION
# ========================================

def valid_number(value):

    if isinstance(value, bool):
        return None

    try:

        number = float(value)

    except (TypeError, ValueError, OverflowError):

        return None

    if not math.isfinite(number):
        return None

    if number < 0:
        return None

    return number


# ========================================
# EMPTY RESULT
# ========================================

def empty_social_result(reason):

    return {

        "social_score": None,

        "data_available": False,

        "social_check_passed": False,

        "signal": "UNKNOWN",

        "mentions_current": None,

        "mentions_previous": None,

        "mention_growth_percent": None,

        "unique_users": None,

        "engagement_rate": None,

        "bot_percent": None,

        "duplicate_percent": None,

        "active_platforms": None,

        "warnings": [reason]

    }


# ========================================
# ADDRESS NORMALIZATION
# ========================================

def normalize_address(address, chain):

    if not isinstance(address, str):
        return None

    address = address.strip()

    if not address:
        return None

    if chain == "ethereum":
        address = address.lower()

    return address


# ========================================
# SOCIAL ANALYSIS
# ========================================

def analyze_social(
    data,
    chain,
    token_address
):

    if not isinstance(data, dict):

        return empty_social_result(
            "Missing social data"
        )

    if chain not in SUPPORTED_CHAINS:

        return empty_social_result(
            "Unsupported blockchain"
        )

    if data.get("chain") != chain:

        return empty_social_result(
            "Blockchain mismatch"
        )

    expected_token = normalize_address(
        token_address,
        chain
    )

    received_token = normalize_address(
        data.get("token_address"),
        chain
    )

    if not expected_token or (
        expected_token != received_token
    ):

        return empty_social_result(
            "Token address mismatch"
        )

    # ====================================
    # DATA QUALITY
    # ====================================

    if data.get("verified_data") is not True:

        return empty_social_result(
            "Unverified social data"
        )

    if data.get("fresh_data") is not True:

        return empty_social_result(
            "Outdated social data"
        )

    if data.get("comparable_windows") is not True:

        return empty_social_result(
            "Inconsistent time periods"
        )

    if data.get("token_match_verified") is not True:

        return empty_social_result(
            "Unverified token identity"
        )

    # ====================================
    # READ METRICS
    # ====================================

    current = valid_number(
        data.get("mentions_current")
    )

    previous = valid_number(
        data.get("mentions_previous")
    )

    unique_users = valid_number(
        data.get("unique_users")
    )

    engagement = valid_number(
        data.get("engagement_rate")
    )

    bot_percent = valid_number(
        data.get("bot_percent")
    )

    duplicate_percent = valid_number(
        data.get("duplicate_percent")
    )

    platforms = valid_number(
        data.get("active_platforms")
    )

    metrics = [

        current,

        previous,

        unique_users,

        engagement,

        bot_percent,

        duplicate_percent,

        platforms

    ]

    if any(value is None for value in metrics):

        return empty_social_result(
            "Invalid social metrics"
        )

    counts = [

        current,

        previous,

        unique_users,

        platforms

    ]

    if not all(value.is_integer() for value in counts):

        return empty_social_result(
            "Invalid social counts"
        )

    current = int(current)

    previous = int(previous)

    unique_users = int(unique_users)

    platforms = int(platforms)

    if not 0 <= engagement <= 100:

        return empty_social_result(
            "Invalid engagement percentage"
        )

    if not 0 <= bot_percent <= 100:

        return empty_social_result(
            "Invalid bot percentage"
        )

    if not 0 <= duplicate_percent <= 100:

        return empty_social_result(
            "Invalid duplicate percentage"
        )

    if unique_users > current:

        return empty_social_result(
            "Inconsistent unique user count"
        )

    if platforms > current:

        return empty_social_result(
            "Inconsistent platform count"
        )

    if current > 0 and (
        platforms == 0 or unique_users == 0
    ):

        return empty_social_result(
            "Missing activity details"
        )

    # ====================================
    # MENTION GROWTH
    # ====================================

    growth = None

    if previous >= MIN_BASELINE_MENTIONS:

        growth = (

            (current - previous)

            / previous

        ) * 100

    # ====================================
    # INITIALIZE SCORING
    # ====================================

    score = 0

    warnings = []

    blocked = False

    # ====================================
    # MENTION GROWTH
    # MAX 25 POINTS
    # ====================================

    if growth is None:

        warnings.append(
            "Insufficient mention history"
        )

    elif growth >= 500:

        score += 25

    elif growth >= 200:

        score += 20

    elif growth >= 100:

        score += 15

    elif growth >= 50:

        score += 10

    elif growth >= 20:

        score += 5

    elif growth < -30:

        warnings.append(
            "Rapidly declining attention"
        )

    # ====================================
    # UNIQUE USERS
    # MAX 20 POINTS
    # ====================================

    if unique_users >= 1000:

        score += 20

    elif unique_users >= 500:

        score += 17

    elif unique_users >= 250:

        score += 14

    elif unique_users >= 100:

        score += 10

    elif unique_users >= 50:

        score += 7

    elif unique_users >= MIN_UNIQUE_USERS:

        score += 4

    else:

        blocked = True

        warnings.append(
            "Too few unique users"
        )

    # ====================================
    # ENGAGEMENT
    # MAX 20 POINTS
    # ====================================

    if engagement >= 15:

        score += 20

    elif engagement >= 10:

        score += 17

    elif engagement >= 7:

        score += 14

    elif engagement >= 5:

        score += 10

    elif engagement >= 3:

        score += 7

    elif engagement >= 1:

        score += 3

    else:

        warnings.append(
            "Very low engagement"
        )

    # ====================================
    # ORGANIC ACTIVITY
    # MAX 20 POINTS
    # ====================================

    if bot_percent < 5:

        score += 20

    elif bot_percent < 10:

        score += 17

    elif bot_percent < 15:

        score += 14

    elif bot_percent < 20:

        score += 10

    elif bot_percent < 30:

        score += 5

    elif bot_percent < MAX_BOT_PERCENT:

        warnings.append(
            "Elevated suspected bot activity"
        )

    else:

        blocked = True

        warnings.append(
            "Excessive suspected bot activity"
        )

    # ====================================
    # MULTI-PLATFORM ACTIVITY
    # MAX 15 POINTS
    # ====================================

    if platforms >= 3:

        score += 15

    elif platforms == 2:

        score += 10

    elif platforms == 1:

        score += 5

    else:

        warnings.append(
            "No active social platforms"
        )

    # ====================================
    # MANIPULATION RISK
    # ====================================

    if duplicate_percent >= MAX_DUPLICATE_PERCENT:

        blocked = True

        warnings.append(
            "Excessive duplicate content"
        )

    elif duplicate_percent >= 40:

        score -= 20

        warnings.append(
            "Possible coordinated promotion"
        )

    elif duplicate_percent >= 25:

        score -= 10

        warnings.append(
            "Elevated duplicate content"
        )

    if current >= 100 and unique_users > 0:

        mentions_per_user = (
            current / unique_users
        )

        if mentions_per_user >= 20:

            score -= 15

            warnings.append(
                "Unusual posting concentration"
            )

    if growth is not None:

        if growth >= 1000 and bot_percent >= 20:

            score -= 20

            warnings.append(
                "Possible artificial hype"
            )

    # ====================================
    # SECURITY LIMITS
    # ====================================

    if bot_percent >= MAX_BOT_PERCENT:
        blocked = True

    if unique_users < MIN_UNIQUE_USERS:
        blocked = True

    if duplicate_percent >= MAX_DUPLICATE_PERCENT:
        blocked = True

    score = max(0, min(100, score))

    if blocked:

        score = min(score, 25)

    # ====================================
    # SIGNAL CLASSIFICATION
    # ====================================

    if blocked:

        signal = "HIGH MANIPULATION RISK"

    elif score 
