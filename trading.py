# ========================================
# EARLY HUNTER AI 1.0
# PAPER TRADING ENGINE
# ========================================

from decimal import Decimal, getcontext
from datetime import datetime, timezone
from copy import deepcopy
from uuid import uuid4
from threading import RLock

from risk_manager import ( 
    evaluate_trade,
    safe_decimal,
    market_data_is_fresh,
    STARTING_CAPITAL,
    STOP_LOSS_PERCENT,
    MAX_DAILY_LOSS_PERCENT,
    MAX_OPEN_POSITIONS,
    MAX_TRADE_NOK
)


getcontext().prec = 40


# ========================================
# TRADING SETTINGS
# ========================================

PAPER_TRADING_ONLY = True

TP1_PERCENT = Decimal("50")
TP2_PERCENT = Decimal("100")
TP3_PERCENT = Decimal("200")

TP1_SELL = Decimal("0.30")
TP2_SELL = Decimal("0.30")
TP3_SELL = Decimal("0.20")

TRAILING_STOP = Decimal("20")

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")


# ========================================
# TIME HELPERS
# ========================================

def utc_now():

    return datetime.now(timezone.utc)


def timestamp():

    return utc_now().timestamp()


# ========================================
# PRICE CALCULATION
# ========================================

def price_change_percent(
    entry_price,
    current_price
):

    entry = safe_decimal(entry_price)
    current = safe_decimal(current_price)

    if entry is None or current is None:
        return None

    if entry <= 0 or current < 0:
        return None

    return (
        (current - entry)
        / entry
        * HUNDRED
    )


# ========================================
# NORMALIZE TOKEN IDENTITY
# ========================================

def token_key(chain, address):

    if not isinstance(address, str):
        return None

    address = address.strip()

    if not address:
        return None

    if chain == "ethereum":
        address = address.lower()

    if chain not in ("solana", "ethereum"):
        return None

    return f"{chain}:{address}"


# ========================================
# PAPER TRADING ENGINE
# ========================================

class PaperTradingEngine:

    def __init__(self):

        self.mode = "PAPER"

        self.cash = STARTING_CAPITAL

        self.positions = {}

        self.history = []

        self.closed_trades = []

        self.day_start_equity = (
            STARTING_CAPITAL
        )

        self.trading_day = utc_now().date()

        self.daily_trades = 0

        self.consecutive_losses = 0

        self.last_loss_timestamp = None

        self.daily_loss_locked = False

        self.emergency_stop = False

        self.trading_enabled = False

        self.lock = RLock()

    # ====================================
    # ENABLE PAPER TRADING
    # ====================================

    def enable_trading(self):

        with self.lock:

            if not PAPER_TRADING_ONLY:
                return False

            if self.mode != "PAPER":
                return False

            if self.emergency_stop:
                return False

            if self.daily_loss_locked:
                return False

            self.trading_enabled = True

            return True

    # ====================================
    # PAUSE NEW PURCHASES
    # ====================================

    def pause_trading(self):

        with self.lock:

            self.trading_enabled = False

            return {
                "status": "PAUSED",
                "mode": "PAPER"
            }

    # ====================================
    # EMERGENCY STOP
    # ====================================

    def activate_emergency_stop(self):

        with self.lock:

            self.emergency_stop = True

            self.trading_enabled = False

            return {

                "status": "EMERGENCY_STOP",

                "open_positions": len(
                    self.positions
                ),

                "mode": "PAPER"

            }

    # ====================================
    # PORTFOLIO VALUE
    # ====================================

    def exposure(self):

        with self.lock:

            return sum(

                (
                    position["amount"]
                    * position["current_price_nok"]

                    for position
                    in self.positions.values()
                ),

                ZERO

            )

    def equity(self):

        with self.lock:

            return self.cash + self.exposure()

    # ====================================
    # CHECK MARKET DATA
    # ====================================

    def prices_are_fresh(self):

        return all(

            market_data_is_fresh(
                position["market_timestamp"]
            )

            for position
            in self.positions.values()

        )

    # ====================================
    # DAILY LOSS CONTROL
    # ====================================

    def check_daily_loss(self):

        with self.lock:

            if self.day_start_equity <= ZERO:

                self.daily_loss_locked = True

                return True

            loss = max(

                ZERO,

                self.day_start_equity
                - self.equity()

            )

            loss_percent = (

                loss
                / self.day_start_equity
                * HUNDRED

            )

            if (
                loss_percent
                >= MAX_DAILY_LOSS_PERCENT
            ):

                self.daily_loss_locked = True

            return self.daily_loss_locked

    # ====================================
    # START NEW UTC DAY
    # ====================================

    def start_new_day(self):

        with self.lock:

            today = utc_now().date()

            if today <= self.trading_day:
                return False

            if not self.prices_are_fresh():
                return False

            self.trading_day = today

            self.day_start_equity = (
                self.equity()
            )

            self.daily_trades = 0

            self.daily_loss_locked = False

            return True

    # ====================================
    # ESTIMATED OPEN RISK
    # ====================================

    def reserved_risk(self):

        total = ZERO

        for position in self.positions.values():

            current_value = (

                position["amount"]
                * position["current_price_nok"]

            )

            stop_value = (

                position["amount"]
                * position["stop_price_nok"]

            )

            price_risk = max(

                ZERO,

                current_value - stop_value

            )

            estimated_exit_cost = (

                position["exit_fee_nok"]

                + current_value

                * position["exit_slippage"]

                / HUNDRED

            )

            total += (

                price_risk
                + estimated_exit_cost

            )

        return total

    # ====================================
    # ACCOUNT STATE FOR RISK MANAGER
    # ====================================

    def account_state(self):

        with self.lock:

            self.check_daily_loss()

            verified = (

                self.prices_are_fresh()

                and self.trading_day
                == utc_now().date()

                and self.cash >= ZERO

            )

            return {

                "mode": self.mode,

                "trading_enabled":
                    self.trading_enabled,

                "emergency_stop":
                    self.emergency_stop,

                "account_verified":
                    verified,

                "leverage_enabled": False,

                "equity_nok": self.equity(),

                "available_cash_nok":
                    self.cash,

                "exposure_nok":
                    self.exposure(),

                "day_start_equity_nok":
                    self.day_start_equity,

                "reserved_risk_nok":
                    self.reserved_risk(),

                "daily_trades":
                    self.daily_trades,

                "open_positions":
                    len(self.positions),

                "consecutive_losses":
                    self.consecutive_losses,

                "last_loss_timestamp":
                    self.last_loss_timestamp,

                "daily_loss_locked":
                    self.daily_loss_locked

            }

    # ====================================
    # SIMULATED BUY
    # ====================================

    def buy(self, token, analysis):

        with self.lock:

            if (
                not PAPER_TRADING_ONLY
                or self.mode != "PAPER"
            ):

                return {
                    "success": False,
                    "reason": "Paper mode required"
                }

            if not isinstance(token, dict):

                return {
                    "success": False,
                    "reason": "Invalid token"
                }

            market = deepcopy(token)

            key = token_key(

                market.get("chain"),

                market.get("token_address")

            )

            if key is None:

                return {
                    "success": False,
                    "reason": "Invalid token identity"
                }

            market["already_owned"] = (
                key in self.positions
            )

            market["pending_order"] = False

            fx_rate = safe_decimal(
                market.get("usd_nok")
            )

            fee = safe_decimal(
                market.get("buy_fee_nok")
            )

                        slippage = safe_decimal(
                market.get("slippage_percent")
            )

            exit_slippage = safe_decimal(
                market.get("exit_slippage_percent")
            )

            price_usd = safe_decimal(
                market.get("price_usd")
            )

            if market["already_owned"]:
                return {
                    "success": False,
                    "reason": "Token already owned"
            
                }

            self.start_new_day()

            account = self.account_state()

            decision = evaluate_trade(
                account,
                market,
                analysis
            )

            if (
                not isinstance(decision, dict)
                or decision.get("approved") is not True
                or decision.get("mode") != "PAPER"
            ):
                reasons = (
                    decision.get("reasons", [])
                    if isinstance(decision, dict)
                    else []
                )

                return {
                    "success": False,
                    "reason": "Risk manager rejected trade",
                    "reasons": reasons
                }

            investment = safe_decimal(
                decision.get("trade_amount_nok")
            )

            values = [
                investment,
                price_usd,
                fx_rate,
                fee,
                exit_fee,
                slippage,
                exit_slippage
            ]

            if any(value is None for value in values):
                return {
                    "success": False,
                    "reason": "Invalid trading values"
                }

            total_cost = investment + fee

            if (
                investment <= ZERO
                or total_cost > MAX_TRADE_NOK
                or total_cost > self.cash
                or len(self.positions) >= MAX_OPEN_POSITIONS
                or self.daily_loss_locked
                or self.emergency_stop
                or not self.trading_enabled
            ):
                return {
                    "success": False,
                    "reason": "Purchase limits exceeded"
                }

            market_price = price_usd * fx_rate

            entry_price = market_price * (
                ONE + slippage / HUNDRED
            )

            if entry_price <= ZERO:
                return {
                    "success": False,
                    "reason": "Invalid entry price"
                }

            quantity = investment / entry_price

            stop_price = entry_price * (
                ONE - STOP_LOSS_PERCENT / HUNDRED
            )

            trade_id = str(uuid4())
            opened_at = timestamp()

            position = {
                "trade_id": trade_id,
                "key": key,
                "chain": market["chain"],
                "token_address": market["token_address"],
                "symbol": market.get("symbol", "UNKNOWN"),
                "opened_at": opened_at,
                "entry_price_nok": entry_price,
                "current_price_nok": market_price,
                "highest_price_nok": market_price,
                "stop_price_nok": stop_price,
                "amount": quantity,
                "original_amount": quantity,
                "investment_nok": investment,
                "total_cost_nok": total_cost,
                "remaining_cost_nok": total_cost,
                "buy_fee_nok": fee,
                "exit_fee_nok": exit_fee,
                "exit_slippage": exit_slippage,
                "market_timestamp": market["market_timestamp"],
                "hunter_score": safe_decimal(
                    analysis.get("hunter_score")
                ),
                "tp1_done": False,
                "tp2_done": False,
                "tp3_done": False,
                "trailing_active": False,
                "moonbag": False,
                "realized_pnl_nok": ZERO,
                "total_received_nok": ZERO
            }

            self.cash -= total_cost
            self.positions[key] = position
            self.daily_trades += 1

            self.history.append({
                "type": "BUY",
                "mode": "PAPER",
                "trade_id": trade_id,
                "key": key,
                "timestamp": opened_at,
                "amount": quantity,
                "price_nok": entry_price,
                "fee_nok": fee,
                "total_cost_nok": total_cost
            })

            self.check_daily_loss()

            return {
                "success": True,
                "mode": "PAPER",
                "action": "BUY",
                "trade_id": trade_id,
                "key": key,
                "position": deepcopy(position),
                "cash_remaining_nok": self.cash
            }

    # ====================================
    # END OF PART 1 - SIMULATED BUY
    # ====================================

    # ====================================
    # PART 2 - SIMULATED SELL
    # ====================================

    def sell(
        self,
        key,
        amount=None,
        reason="MANUAL_SELL"
    ):

        with self.lock:

            if (
                not PAPER_TRADING_ONLY
                or self.mode != "PAPER"
            ):
                return {
                    "success": False,
                    "reason": "Paper mode required"
                }

            if not isinstance(key, str):
                return {
                    "success": False,
                    "reason": "Invalid position key"
                }

            position = self.positions.get(key)

            if position is None:
                return {
                    "success": False,
                    "reason": "Position not found"
                }

            if not market_data_is_fresh(
                position["market_timestamp"]
            ):
                return {
                    "success": False,
                    "reason": "Expired market price"
                }

            self.start_new_day()

            available = position["amount"]

            if amount is None:
                quantity = available
            else:
                quantity = safe_decimal(amount)

            if (
                quantity is None
                or quantity <= ZERO
                or quantity > available
            ):
                return {
                    "success": False,
                    "reason": "Invalid sell quantity"
                }

            price = position["current_price_nok"]
            fee = position["exit_fee_nok"]
            slippage = position["exit_slippage"]

            if (
                price < ZERO
                or fee < ZERO
                or not ZERO <= slippage < HUNDRED
            ):
                return {
                    "success": False,
                    "reason": "Invalid exit data"
                }

            exit_price = price * (
                ONE - slippage / HUNDRED
            )

            gross = quantity * exit_price
            net = gross - fee

            if self.cash + net < ZERO:
                return {
                    "success": False,
                    "reason": "Insufficient cash for exit fee"
                }

            full_exit = quantity == available

            remaining_cost = position[
                "remaining_cost_nok"
            ]

            if full_exit:
                cost = remaining_cost
            else:
                cost = (
                    remaining_cost
                    * quantity
                    / available
                )

            profit = net - cost
            sold_at = timestamp()

            self.cash += net

            position["amount"] -= quantity
            position["remaining_cost_nok"] -= cost
            position["realized_pnl_nok"] += profit
            position["total_received_nok"] += net

            event = {
                "type": "SELL",
                "mode": "PAPER",
                "trade_id": position["trade_id"],
                "key": key,
                "symbol": position["symbol"],
                "timestamp": sold_at,
                "reason": reason,
                "amount": quantity,
                "price_nok": exit_price,
                "gross_nok": gross,
                "fee_nok": fee,
                "net_received_nok": net,
                "cost_basis_nok": cost,
                "profit_nok": profit,
                "full_exit": full_exit
            }

            self.history.append(event)

            if full_exit:

                total_profit = position[
                    "realized_pnl_nok"
                ]

                position["closed_at"] = sold_at
                position["close_reason"] = reason

                self.closed_trades.append(
                    deepcopy(position)
                )

                del self.positions[key]

                if total_profit < ZERO:
                    self.consecutive_losses += 1
                    self.last_loss_timestamp = sold_at
                else:
                    self.consecutive_losses = 0

            self.check_daily_loss()

            return {
                "success": True,
                "mode": "PAPER",
                "action": "SELL",
                "event": deepcopy(event),
                "remaining_amount": position["amount"],
                "cash_remaining_nok": self.cash
            }

    # ====================================
    # END OF PART 2 - SIMULATED SELL
    # ====================================

    # ====================================
    # PART 3 - MARKET PRICE AND STOP LOSS
    # ====================================

    def update_market_price(
        self,
        key,
        market_price_nok
    ):

        with self.lock:

            position = self.positions.get(key)

            if position is None:
                return {
                    "success": False,
                    "reason": "Position not found"
                }

            # Validate incoming market price

            try:
                price_nok = safe_decimal(
                    market_price_nok
                )

                if (
                    price_nok is None
                    or not price_nok.is_finite()
                    or price_nok <= ZERO
                ):
                    return {
                        "success": False,
                        "reason": "Invalid market price"
                    }

            except (ValueError, TypeError, ArithmeticError):
                return {
                    "success": False,
                    "reason": "Price conversion failed"
                }

            # Read position values

            entry_price = position["entry_price_nok"]
            stop_price = position["stop_price_nok"]
            highest_price = position["highest_price_nok"]

            if entry_price <= ZERO:
                return {
                    "success": False,
                    "reason": "Invalid entry price"
                }

            if stop_price <= ZERO:
                return {
                    "success": False,
                    "reason": "Invalid stop price"
                }

            # Update current market price

            position["current_price_nok"] = price_nok

            update_time = timestamp()

            position["market_timestamp"] = update_time
            position["last_price_update"] = update_time

          

            # Register highest observed price

            if price_nok > highest_price:

                position["highest_price_nok"] = price_nok

            # Calculate price change percentage

            change_percent = (
                (price_nok - entry_price)
                / entry_price
            ) * 100

            position["price_change_percent"] = (
                change_percent
            )

            # Calculate gross market value

            market_value = (
                position["amount"] * price_nok
            )

            position["market_value_nok"] = (
                market_value
            )

            # Unrealized profit or loss
            # Before exit fees and slippage

            unrealized_pnl = (
                market_value
                - position["remaining_cost_nok"]
            )

            position["unrealized_pnl_nok"] = (
                unrealized_pnl
            )

            # Automatic stop loss

            if price_nok <= stop_price:

                return self.sell(
                    key,
                    reason="STOP_LOSS_TRIGGERED"
                )

            # Price update completed

            return {
                "success": True,
                "action": "HOLD",
                "key": key,
                "current_price_nok": str(price_nok),
                "highest_price_nok": str(
                    position["highest_price_nok"]
                ),
                "stop_price_nok": str(stop_price),
                "change_percent": str(change_percent),
                "market_value_nok": str(market_value),
                "unrealized_pnl_nok": str(
                    unrealized_pnl
                )
            }

    # ====================================
    # END OF PART 3 - MARKET PRICE
    # ====================================

    # ====================================
    # PART 4B - AUTOMATIC TAKE PROFIT
    # ====================================

    def check_take_profit(self, key):

        from decimal import Decimal

        with self.lock:

            position = self.positions.get(key)

            if not position:
                return {
                    "success": False,
                    "reason": "Position not found"
                }

            entry_price = safe_decimal(
                position["entry_price_nok"]
            )

            current_price = safe_decimal(
                position["current_price_nok"]
            )

            original_amount = safe_decimal(
                position["original_amount"]
            )

            values = (
                entry_price,
                current_price,
                original_amount
            )

            if any(
                value is None
                or not value.is_finite()
                or value <= ZERO
                for value in values
            ):
                return {
                    "success": False,
                    "reason": "Invalid position data"
                }

            targets = (
                (
                    "tp1_done",
                    Decimal("1.50"),
                    Decimal("0.30"),
                    "TAKE_PROFIT_1"
                ),
                (
                    "tp2_done",
                    Decimal("2.00"),
                    Decimal("0.30"),
                    "TAKE_PROFIT_2"
                ),
                (
                    "tp3_done",
                    Decimal("3.00"),
                    Decimal("0.20"),
                    "TAKE_PROFIT_3"
                )
            )

            completed = []

            for flag, multiplier, fraction, reason in targets:

                position = self.positions.get(key)

                if not position:
                    break

                if position[flag]:
                    continue

                target_price = entry_price * multiplier

                if current_price < target_price:
                    break

                sell_amount = original_amount * fraction

                result = self.sell(
                    key,
                    amount=sell_amount,
                    reason=reason
                )

                if not result.get("success", False):
                    return {
                        "success": False,
                        "reason": result.get(
                            "reason",
                            "Take profit sale failed"
                        ),
                        "completed": completed
                    }

                completed.append(reason)

                position = self.positions.get(key)

                if not position:
                    break

                position[flag] = True

            return {
                "success": True,
                "completed": completed
            }

    # ====================================
    # END OF PART 4B - AUTOMATIC TAKE PROFIT
    # ====================================
    
    
    # ====================================
    # PART 4C - TRAILING STOP AND MOONBAG
    # ====================================

    def check_trailing_stop(self, key):

        from decimal import Decimal, InvalidOperation

        with self.lock:

            position = self.positions.get(key)

            if not position:
                return {
                    "success": False,
                    "reason": "Position not found"
                }

            # Activate only after TP3
            if not position.get("tp3_done", False):
                return {
                    "success": True,
                    "trailing_active": False
                }

            try:
                current_price = Decimal(
                    str(position.get("current_price_nok"))
                )

                if (
                    not current_price.is_finite()
                    or current_price <= Decimal("0")
                ):
                    return {
                        "success": False,
                        "reason": "Invalid current price"
                    }

                if position.get("trailing_active", False):
                    peak_price = Decimal(
                        str(position.get("trailing_peak_nok"))
                    )
                else:
                    peak_price = current_price

                if (
                    not peak_price.is_finite()
                    or peak_price <= Decimal("0")
                ):
                    return {
                        "success": False,
                        "reason": "Invalid trailing peak"
                    }

            except (InvalidOperation, ValueError, TypeError):
                return {
                    "success": False,
                    "reason": "Invalid trailing price data"
                }

            # Activate moonbag
            position["moonbag"] = True
            position["trailing_active"] = True

            # Update highest price after activation
            peak_price = max(
                peak_price,
                current_price
            )

            position["trailing_peak_nok"] = peak_price

            # 20 percent trailing stop
            trailing_percent = Decimal("0.20")

            trailing_price = peak_price * (
                Decimal("1") - trailing_percent
            )

            position["trailing_stop_nok"] = trailing_price

            # Sell remaining simulated position
            if current_price <= trailing_price:

                return self.sell(
                    key,
                    reason="TRAILING_STOP_TRIGGERED"
                )

            return {
                "success": True,
                "trailing_active": True,
                "moonbag": True,
                "current_price_nok": str(current_price),
                "trailing_peak_nok": str(peak_price),
                "trailing_stop_nok": str(trailing_price)
            }

    # ====================================
    # END OF PART 4C - TRAILING STOP
    # ====================================
