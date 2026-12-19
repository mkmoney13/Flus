# ========================================
# EARLY HUNTER AI 1.0
# HOLDER ANALYSIS ENGINE
# ========================================

import math


# ========================================
# SETTINGS
# ========================================

MIN_HOLDERS = 100

MAX_SINGLE_HOLDER_PERCENT = 8
MAX_TOP_10_PERCENT = 35
MAX_DEVELOPER_PERCENT = 5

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

def empty_holder_result(reason):

    return {

        "holder_score": None,

        "data_available": False,

        "holder_check_passed": False,

        "risk_level": "UNKNOWN",

        "total_holders": None,

        "largest_holder_percent": None,

        "top_10_percent": None,

        "developer_percent": None,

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
# MAIN HOLDER ANALYSIS
# ========================================

def analyze_holders(
    data,
    chain,
    token_address
):

    if not isinstance(data, dict):

        return empty_holder_result(
            "Missing holder data"
        )

    if chain not in SUPPORTED_CHAINS:

        return empty_holder_result(
            "Unsupported blockchain"
        )

    if data.get("chain") != chain:

        return empty_holder_result(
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
        received_token != expected_token
    ):

        return empty_holder_result(
            "Token address mismatch"
        )

    # ====================================
    # DATA QUALITY CHECKS
    # ====================================

    if data.get("verified_data") is not True:

        return empty_holder_result(
            "Unverified holder data"
        )

    if data.get("complete_snapshot") is not True:

        return empty_holder_result(
            "Incomplete holder snapshot"
        )

    if data.get("fresh_data") is not True:

        return empty_holder_result(
            "Outdated holder data"
        )

    if data.get("developer_identified") is not True:

        return empty_holder_result(
            "Developer ownership unknown"
        )

    if data.get("exclusions_verified") is not True:

        return empty_holder_result(
            "Unverified holder exclusions"
        )

    # ====================================
    # READ HOLDER METRICS
    # ====================================

    total_holders = valid_number(
        data.get("total_holders")
    )

    largest_holder = valid_number(
        data.get("largest_holder_percent")
    )

    top_10 = valid_number(
        data.get("top_10_percent")
    )

    developer = valid_number(
        data.get("developer_percent")
    )

    metrics = [

        total_holders,

        largest_holder,

        top_10,

        developer

    ]

    if any(value is None for value in metrics):

        return empty_holder_result(
            "Invalid holder metrics"
        )

    if not total_holders.is_integer():

        return empty_holder_result(
            "Invalid holder count"
        )

    total_holders = int(total_holders)

    if total_holders < 1:

        return empty_holder_result(
            "No holders found"
        )

    if not 0 < largest_holder <= 100:

        return empty_holder_result(
            "Invalid largest holder percentage"
        )

    if not 0 < top_10 <= 100:

        return empty_holder_result(
            "Invalid top 10 percentage"
        )

    if not 0 <= developer <= 100:

        return empty_holder_result(
            "Invalid developer percentage"
        )

    if top_10 < largest_holder:

        return empty_holder_result(
            "Inconsistent holder distribution"
        )

    if top_10 > (
        largest_holder * min(10, total_holders)
        + 0.000001
    ):

        return empty_holder_result(
            "Impossible top holder distribution"
        )

    # ====================================
    # SCORING SYSTEM
    # ====================================

    score = 0

    warnings = []

    blocked = False

    # ====================================
    # LARGEST HOLDER
    # MAX 30 POINTS
    # ====================================

    if largest_holder < 1:

        score += 30

    elif largest_holder < 3:

        score += 25

    elif largest_holder < 5:

        score += 15

    elif largest_holder < 8:

        score += 5

    else:

        blocked = True

        warnings.append(
            "Excessive single wallet ownership"
        )

    if 3 <= largest_holder < 8:

        warnings.append(
            "Elevated single wallet concentration"
        )

    # ====================================
    # TOP 10 HOLDERS
    # MAX 30 POINTS
    # ====================================

    if top_10 < 10:

        score += 30

    elif top_10 < 15:

        score += 25

    elif top_10 < 20:

        score += 20

    elif top_10 < 25:

        score += 15

    elif top_10 < MAX_TOP_10_PERCENT:

        score += 5

    else:

        blocked = True

        warnings.append(
            "Top 10 holders control too much"
        )

    if 20 <= top_10 < MAX_TOP_10_PERCENT:

        warnings.append(
            "Elevated top 10 concentration"
        )

    # ====================================
    # DEVELOPER OWNERSHIP
    # MAX 25 POINTS
    # ====================================

    if developer < 0.5:

        score += 25

    elif developer < 1:

        score += 20

    elif developer < 2:

        score += 15

    elif developer < 3:

        score += 10

    elif developer < MAX_DEVELOPER_PERCENT:

        score += 5

    else:

        blocked = True

        warnings.append(
            "Excessive developer ownership"
        )

    if 2 <= developer < MAX_DEVELOPER_PERCENT:

        warnings.append(
            "Elevated developer ownership"
        )

    # ====================================
    # TOTAL HOLDER COUNT
    # MAX 15 POINTS
    # ====================================

    if total_holders >= 2000:

        score += 15

    elif total_holders >= 1000:

        score += 12

    elif total_holders >= 500:

        score += 10

    elif total_holders >= 250:

        score += 7

    elif total_holders >= MIN_HOLDERS:

        score += 4

    else:

        blocked = True

        warnings.append(
            "Too few token holders"
        )

    if MIN_HOLDERS <= total_holders < 500:

        warnings.append(
            "Limited holder distribution"
        )

    # ====================================
    # HARD SECURITY BLOCKS
    # ====================================

    if largest_holder >= MAX_SINGLE_HOLDER_PERCENT:
        blocked = True

    if top_10 >= MAX_TOP_10_PERCENT:
        blocked = True

    if developer >= MAX_DEVELOPER_PERCENT:
        blocked = True

    if total_holders < MIN_HOLDERS:
        blocked = True

    score = max(0, min(100, score))

    if blocked:

        score = min(score, 30)

    # ====================================
    # RISK CLASSIFICATION
    # ====================================

    if blocked:

        risk_level = "CRITICAL"

    elif score >= 85 and not warnings:

        risk_level = "LOW"

    elif score >= 65:

        risk_level = "MODERATE"

    elif score >= 45:

        risk_level = "HIGH"

    else:

        risk_level = "VERY HIGH"

    # ====================================
    # HOLDER APPROVAL
    # ====================================

    holder_check_passed = (

        not blocked

        and score >= 70

    )

    # ====================================
    # FINAL RESULT
    # ====================================

    return {

        "holder_score": score,

        "data_available": True,

        "holder_check_passed":
            holder_check_passed,

        "risk_level": risk_level,

        "total_holders": total_holders,

        "largest_holder_percent":
            round(largest_holder, 4),

        "top_10_percent":
            round(top_10, 4),

        "developer_percent":
            round(developer, 4),

        "warnings": warnings

    }
