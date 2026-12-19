import os
from dotenv import load_dotenv

load_dotenv()
DEXSCREENER_API_URL = "https://api.dexscreener.com"
# =====================================
# EARLY HUNTER AI 1.0
# =====================================

BOT_NAME = "EARLY HUNTER AI"
VERSION = "1.0"

# =====================================
# HANDELSMODUS
# =====================================

PAPER_TRADING = True
LIVE_TRADING = False

START_BALANCE_NOK = 500.0
CURRENCY = "NOK"

# =====================================
# BLOCKCHAINS
# =====================================

ENABLED_CHAINS = [
    "solana",
    "ethereum"
]

# =====================================
# STRATEGIER
# =====================================

SNIPING_ENABLED = True
EARLY_GEMS_ENABLED = True
SMART_MONEY_ENABLED = True

# =====================================
# RISIKOSTYRING
# =====================================

MAX_POSITION_NOK = 15.0
MAX_OPEN_POSITIONS = 3

STOP_LOSS_PERCENT = 15.0
MAX_DAILY_LOSS_PERCENT = 5.0

LEVERAGE_ENABLED = False

# =====================================
# AUTOMATISK GEVINSTSIKRING
# =====================================

TAKE_PROFIT_LEVELS = [
    {"profit_percent": 50, "sell_percent": 30},
    {"profit_percent": 100, "sell_percent": 30},
    {"profit_percent": 200, "sell_percent": 40}
]

# Salgsandelene gjelder opprinnelig posisjon

# =====================================
# EARLY HUNTER SCORE
# =====================================

MIN_HUNTER_SCORE = 85

SCORE_WEIGHTS = {
    "smart_money": 25,
    "volume_momentum": 20,
    "security": 20,
    "holder_distribution": 15,
    "social_hype": 10,
    "liquidity": 10
}

# =====================================
# MARKEDSFILTER
# =====================================

MIN_LIQUIDITY_USD = 10000
MIN_VOLUME_24H_USD = 20000

MIN_TOKEN_AGE_MINUTES = 5
MAX_TOKEN_AGE_HOURS = 72

MAX_SINGLE_HOLDER_PERCENT = 10
MAX_TOP10_HOLDERS_PERCENT = 35

# =====================================
# SIKKERHET
# =====================================

RUG_CHECK_ENABLED = True
HONEYPOT_CHECK_ENABLED = True

REQUIRE_VERIFIED_SECURITY = True
REJECT_UNKNOWN_SECURITY = True

CHECK_MINT_AUTHORITY = True
CHECK_FREEZE_AUTHORITY = True

# =====================================
# MARKEDSSKANNING
# =====================================

SCAN_INTERVAL_SECONDS = 30
POSITION_CHECK_SECONDS = 10

AUTO_SCAN = True

# =====================================
# SIMULERTE HANDELSKOSTNADER
# =====================================

SIMULATED_SLIPPAGE_PERCENT = 2.0
SIMULATED_FEE_PERCENT = 0.5

# =====================================
# SELVFORBEDRENDE ANALYSE
# =====================================

LEARNING_ENABLED = True
TRADE_LOGGING = True

MIN_TRADES_BEFORE_REVIEW = 100
LEARNING_INTERVAL_HOURS = 24

AUTO_APPLY_STRATEGY_CHANGES = False
ALLOW_RISK_LIMIT_CHANGES = False

# =====================================
# DATABASE
# =====================================

DATABASE_PATH = "early_hunter.db"

# =====================================
# TELEGRAM
# =====================================

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# =====================================
# SIKKERHETSKONTROLL
# =====================================

if LIVE_TRADING or not PAPER_TRADING:
    raise RuntimeError(
        "Kun simulert handel er tillatt."
    )

if sum(SCORE_WEIGHTS.values()) != 100:
    raise ValueError(
        "Hunter Score må summere til 100."
    )

if sum(
    level["sell_percent"]
    for level in TAKE_PROFIT_LEVELS
) != 100:
    raise ValueError(
        "Salgsandelene må summere til 100."
    )
