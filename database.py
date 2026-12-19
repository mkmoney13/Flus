import os
import aiosqlite
from datetime import datetime, timezone

DATABASE_PATH = os.getenv(
    "DATABASE_PATH",
    "early_hunter.db"
)

START_BALANCE = 500.0


def current_time():
    return datetime.now(timezone.utc).isoformat()


async def init_database():

    async with aiosqlite.connect(DATABASE_PATH) as db:

        await db.execute("""
            CREATE TABLE IF NOT EXISTS wallet (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                balance REAL NOT NULL CHECK (balance >= 0),
                starting_balance REAL NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_name TEXT,
                token_address TEXT NOT NULL,
                blockchain TEXT NOT NULL,
                strategy TEXT,
                entry_price REAL NOT NULL,
                exit_price REAL,
                investment REAL NOT NULL,
                quantity REAL NOT NULL,
                profit_loss REAL DEFAULT 0,
                profit_percent REAL DEFAULT 0,
                fees REAL DEFAULT 0,
                slippage REAL DEFAULT 0,
                hunter_score REAL,
                status TEXT DEFAULT 'OPEN',
                opened_at TEXT NOT NULL,
                closed_at TEXT,
                exit_reason TEXT
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_name TEXT,
                token_address TEXT NOT NULL,
                blockchain TEXT NOT NULL,
                price REAL,
                liquidity REAL,
                volume REAL,
                market_cap REAL,
                hunter_score REAL,
                risk_level TEXT,
                approved INTEGER DEFAULT 0,
                scanned_at TEXT NOT NULL
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS learning (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy TEXT NOT NULL,
                total_trades INTEGER DEFAULT 0,
                winning_trades INTEGER DEFAULT 0,
                losing_trades INTEGER DEFAULT 0,
                win_rate REAL DEFAULT 0,
                average_profit REAL DEFAULT 0,
                average_loss REAL DEFAULT 0,
                total_profit REAL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                date TEXT PRIMARY KEY,
                starting_balance REAL NOT NULL,
                ending_balance REAL,
                total_trades INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                profit_loss REAL DEFAULT 0,
                trading_paused INTEGER DEFAULT 0
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        await db.execute("""
            INSERT OR IGNORE INTO wallet
            (id, balance, starting_balance, updated_at)
            VALUES (1, ?, ?, ?)
        """, (
            START_BALANCE,
            START_BALANCE,
            current_time()
        ))

        await db.commit()

    print("EARLY HUNTER database ready")


async def get_balance():

    async with aiosqlite.connect(DATABASE_PATH) as db:

        async with db.execute(
            "SELECT balance FROM wallet WHERE id = 1"
        ) as cursor:

            result = await cursor.fetchone()

            if result is None:
                raise RuntimeError("Wallet not initialized")

            return result[0]


async def get_open_trades():

    async with aiosqlite.connect(DATABASE_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM trades
            WHERE status = 'OPEN'
        """) as cursor:

            rows = await cursor.fetchall()

            return [dict(row) for row in rows]


async def save_scan(
    token_name,
    token_address,
    blockchain,
    price,
    liquidity,
    volume,
    market_cap,
    hunter_score,
    risk_level,
    approved=False
):

    async with aiosqlite.connect(DATABASE_PATH) as db:

        await db.execute("""
            INSERT INTO scans (
                token_name,
                token_address,
                blockchain,
                price,
                liquidity,
                volume,
                market_cap,
                hunter_score,
                risk_level,
                approved,
                scanned_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            token_name,
            token_address,
            blockchain,
            price,
            liquidity,
            volume,
            market_cap,
            hunter_score,
            risk_level,
            int(approved),
            current_time()
        ))

        await db.commit()


async def log_event(level, message):

    async with aiosqlite.connect(DATABASE_PATH) as db:

        await db.execute("""
            INSERT INTO bot_logs (
                level,
                message,
                created_at
            )
            VALUES (?, ?, ?)
        """, (
            level,
            message,
            current_time()
        ))

        await db.commit()


async def get_performance():

    async with aiosqlite.connect(DATABASE_PATH) as db:

        async with db.execute("""
            SELECT
                COUNT(*),
                COALESCE(SUM(
                    CASE WHEN profit_loss > 0
                    THEN 1 ELSE 0 END
                ), 0),
                COALESCE(SUM(
                    CASE WHEN profit_loss < 0
                    THEN 1 ELSE 0 END
                ), 0),
                COALESCE(SUM(profit_loss), 0)
            FROM trades
            WHERE status = 'CLOSED'
        """) as cursor:

            total, wins, losses, profit = (
                await cursor.fetchone()
            )

            return {
                "total_trades": total,
                "wins": wins,
                "losses": losses,
                "profit": round(profit, 2),
                "win_rate": round(
                    wins / total * 100, 2
                ) if total else 0.0
            }
