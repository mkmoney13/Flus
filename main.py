# ========================================
# EARLY HUNTER AI 1.0
# MAIN SYSTEM CONTROLLER
# PHASE 1 - STARTUP VALIDATION
# PAPER TRADING ONLY
# ========================================

import ast
import logging
import os
import sys

from pathlib import Path
from datetime import datetime, timezone


# ========================================
# SYSTEM SETTINGS
# ========================================

BOT_NAME = "EARLY HUNTER AI"

BOT_VERSION = "1.0"

PAPER_TRADING_ONLY = True

LIVE_TRADING_ENABLED = False

AUTO_TRADING_ENABLED = False

BASE_DIR = Path(__file__).resolve().parent


# ========================================
# REQUIRED PROJECT FILES
# ========================================

REQUIRED_FILES = [

    "requirements.txt",

    "config.py",

    "database.py",

    "scanner.py",

    "security.py",

    "scoring.py",

    "smart_money.py",

    "holders.py",

    "social.py",

    "risk_manager.py",

    "trading.py",

    "learning.py",

    "telegram_bot.py"

]


# ========================================
# LOGGING
# ========================================

logging.basicConfig(

    level=logging.INFO,

    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )

)

logger = logging.getLogger("EarlyHunter")


# ========================================
# SYSTEM BANNER
# ========================================

def show_banner():

    print()

    print("=" * 45)

    print("       EARLY HUNTER AI 1.0")

    print("=" * 45)

    print("MODE: PAPER TRADING ONLY")

    print("LIVE TRADING: DISABLED")

    print("AUTO TRADING: DISABLED")

    print("STARTING CAPITAL: 500 NOK")

    print("NETWORKS: SOLANA / ETHEREUM")

    print("=" * 45)

    print()


# ========================================
# SAFETY VALIDATION
# ========================================

def validate_safety():

    if PAPER_TRADING_ONLY is not True:

        raise RuntimeError(
            "Paper trading must be enabled"
        )

    if LIVE_TRADING_ENABLED is not False:

        raise RuntimeError(
            "Live trading is prohibited"
        )

    if AUTO_TRADING_ENABLED is not False:

        raise RuntimeError(
            "Automatic trading is not ready"
        )

    logger.info(
        "Startup safety flags verified"
    )

    return True


# ========================================
# PROJECT FILE VALIDATION
# ========================================

def validate_files():

    missing = []

    empty = []

    for filename in REQUIRED_FILES:

        path = BASE_DIR / filename

        if not path.is_file():

            missing.append(filename)

            logger.error(
                "MISSING: %s",
                filename
            )

            continue

        if path.stat().st_size == 0:

            empty.append(filename)

            logger.error(
                "EMPTY: %s",
                filename
            )

            continue

        logger.info(
            "FILE OK: %s",
            filename
        )

    if missing or empty:

        return False

    return True


# ========================================
# PYTHON SYNTAX VALIDATION
# ========================================

def validate_syntax():

    errors = []

    for filename in REQUIRED_FILES:

        if not filename.endswith(".py"):

            continue

        path = BASE_DIR / filename

        try:

            source = path.read_text(
                encoding="utf-8-sig"
            )

            compile(
                source,
                filename,
                "exec"
            )

            logger.info(
                "SYNTAX OK: %s",
                filename
            )

        except SyntaxError as error:

            errors.append(filename)

            logger.error(

                "SYNTAX ERROR: %s | "
                "Line %s | %s",

                filename,

                error.lineno,

                error.msg

            )

        except (OSError, UnicodeError):

            errors.append(filename)

            logger.error(
                "Cannot read: %s",
                filename
            )

    return len(errors) == 0


# ========================================
# MODULE STRUCTURE INSPECTION
# ========================================

def inspect_modules():

    logger.info(
        "Inspecting project structure"
    )

    for filename in REQUIRED_FILES:

        if not filename.endswith(".py"):

            continue

        path = BASE_DIR / filename

        source = path.read_text(
            encoding="utf-8-sig"
        )

        tree = ast.parse(
            source,
            filename=filename
        )

        print()

        print("-" * 45)

        print(filename)

        print("-" * 45)

        for node in tree.body:

            if isinstance(node, ast.ClassDef):

                print(
                    "CLASS:",
                    node.name
                )

                for item in node.body:

                    if isinstance(

                        item,

                        (
                            ast.FunctionDef,
                            ast.AsyncFunctionDef
                        )

                    ):

                        print(
                            "  METHOD:",
                            item.name
                        )

            elif isinstance(

                node,

                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef
                )

            ):

                print(
                    "FUNCTION:",
                    node.name
                )

    print()


# ========================================
# TELEGRAM ENVIRONMENT CHECK
# ========================================

def validate_environment():

    token = os.getenv(
        "TELEGRAM_BOT_TOKEN"
    )

    owner_id = os.getenv(
        "TELEGRAM_OWNER_ID"
    )

    ready = True

    if not token:

        logger.warning(
            "Telegram token not configured"
        )

        ready = False

    else:

        logger.info(
            "Telegram token configured"
        )

    if (

        not owner_id

        or not owner_id.isascii()

        or not owner_id.isdigit()

        or owner_id.strip("0") == ""

    ):

        logger.warning(
            "Telegram owner ID not configured"
        )

        ready = False

    else:

        logger.info(
            "Telegram owner ID configured"
        )

    return ready


# ========================================
# SYSTEM REPORT
# ========================================

def system_report(telegram_configured):

    current_time = datetime.now(
        timezone.utc
    )

    print()

    print("=" * 45)

    print("         SYSTEM REPORT")

    print("=" * 45)

    print(
        "TIME:",
        current_time.strftime(
            "%Y-%m-%d %H:%M UTC"
        )
    )

    print("PROJECT FILES: OK")

    print("PYTHON SYNTAX: OK")

    print("STARTUP FLAGS: OK")

    print(

        "TELEGRAM SETTINGS:",

        "PRESENT"

        if telegram_configured

        else "NOT CONFIGURED"

    )

    print("DATABASE: NOT TESTED")

    print("MARKET DATA: NOT CONNECTED")

    print("SECURITY API: NOT CONNECTED")

    print("MODULE INTEGRATION: PENDING")

    print("PAPER TRADING: PAUSED")

    print("LIVE TRADING: DISABLED")

    print("=" * 45)

    print()


# ========================================
# MAIN STARTUP SEQUENCE
# ========================================

def main():

    show_banner()

    try:

        logger.info(
            "Starting system validation"
        )

        validate_safety()

        if not validate_files():

            logger.error(
                "Project file validation failed"
            )

            return 1

        if not validate_syntax():

            logger.error(
                "Python syntax validation failed"
            )

            return 1

        inspect_modules()

        telegram_configured = (
            validate_environment()
        )

        system_report(
            telegram_configured
        )

        logger.info(
            "Static validation completed"
        )

        logger.info(
            "Trading remains disabled"
        )

        return 0

    except KeyboardInterrupt:

        logger.warning(
            "Startup interrupted"
        )

        return 130

    except Exception as error:

        logger.error(

            "Startup failed: %s",

            type(error).__name__

        )

        return 1


# ========================================
# APPLICATION ENTRY POINT
# ========================================

if __name__ == "__main__":

    sys.exit(main())
