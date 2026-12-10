import json
import sys
from dataclasses import dataclass


STEP_MS = 15 * 60_000
PBTC_PER_BTC = 10**12
QTY_PER_UNIT = 10**12
EMA_SCALE = 10**6
MAX_POSITIONS = 3
BUY_PCT = 25
SELL_PCT = 100
STOP_LOSS_PCT = 5
DRAWDOWN_LIMIT_PCT = 8
HOLD = {"action": "hold"}
PRICE_FIELDS = ("open", "high", "low", "close")
CANDLE_FIELDS = {"asset", "t", "volume", *PRICE_FIELDS}


def decimal_integer(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    raise ValueError("expected a decimal integer string")


def reject_non_integer(value):
    raise ValueError("expected an integer JSON number")


def parse_candle(raw):
    candle = json.loads(
        raw.decode("utf-8"),
        parse_float=reject_non_integer,
        parse_constant=reject_non_integer,
    )
    if not isinstance(candle, dict) or candle.keys() != CANDLE_FIELDS:
        raise ValueError("expected a candle object")

    asset, timestamp = candle["asset"], candle["t"]
    if not isinstance(asset, str) or not asset.strip():
        raise ValueError("expected an asset symbol")
    if type(timestamp) is not int or timestamp < 0:
        raise ValueError("expected a close timestamp in milliseconds")

    volume = candle["volume"]
    if type(volume) is not int:
        volume = decimal_integer(volume)
    if volume < 0:
        raise ValueError("expected nonnegative volume")

    open_price, high, low, close = (decimal_integer(candle[key]) for key in PRICE_FIELDS)
    if min(open_price, close) <= 0 or low > min(open_price, close) or high < max(open_price, close):
        raise ValueError("invalid OHLC prices")
    return asset, timestamp, open_price, close


def after_fee(amount):
    return amount * 9970 // 10_000


@dataclass
class Trend:
    timestamp: int
    close: int
    fast: int
    slow: int


@dataclass
class Position:
    quantity: int
    entry_price: int


@dataclass
class PendingOrder:
    fill_time: int
    side: str
    amount: int  # Cash for a buy, quantity for a sell.


class Bot:
    def __init__(self):
        self.trends = {}
        self.positions = {}
        self.pending = {}
        self.cash = PBTC_PER_BTC
        self.peak_equity = self.cash

    def settle_order(self, asset, timestamp, open_price):
        order = self.pending.pop(asset, None)
        if order is None or timestamp != order.fill_time:
            return

        if order.side == "buy":
            quantity = after_fee(order.amount) * QTY_PER_UNIT // open_price
            if quantity:
                self.cash -= order.amount
                self.positions[asset] = Position(quantity, open_price)
        else:
            position = self.positions[asset]
            self.cash += after_fee(order.amount * open_price // QTY_PER_UNIT)
            position.quantity -= order.amount
            if not position.quantity:
                del self.positions[asset]

    def decide(self, asset, timestamp, open_price, close):
        trend = self.trends.get(asset)
        if trend is not None and timestamp <= trend.timestamp:
            return HOLD

        self.settle_order(asset, timestamp, open_price)
        scaled_close = close * EMA_SCALE
        if trend is None:
            trend = Trend(timestamp, close, scaled_close, scaled_close)
            self.trends[asset] = trend
        else:
            trend.timestamp = timestamp
            trend.close = close
            # EMA weights are 2/7 and 2/25, rounded to the nearest fixed-point unit.
            trend.fast = (5 * trend.fast + 2 * scaled_close + 3) // 7
            trend.slow = (23 * trend.slow + 2 * scaled_close + 12) // 25

        equity = self.cash + sum(
            position.quantity * self.trends[symbol].close // QTY_PER_UNIT
            for symbol, position in self.positions.items()
        )
        self.peak_equity = max(self.peak_equity, equity)
        fill_time = timestamp + STEP_MS

        position = self.positions.get(asset)
        if position is not None:
            stop_hit = close * 100 <= position.entry_price * (100 - STOP_LOSS_PCT)
            if trend.fast < trend.slow or stop_hit:
                quantity = min(position.quantity, equity * QTY_PER_UNIT // close)
                if quantity:
                    self.pending[asset] = PendingOrder(fill_time, "sell", quantity)
                    return {"action": "sell", "pct": SELL_PCT}
            return HOLD

        if trend.fast <= trend.slow or equity * 100 < self.peak_equity * (100 - DRAWDOWN_LIMIT_PCT):
            return HOLD

        waiting_buys = [order.amount for order in self.pending.values() if order.side == "buy"]
        spend = equity * BUY_PCT // 100
        if len(self.positions) + len(waiting_buys) < MAX_POSITIONS and 0 < spend <= self.cash - sum(waiting_buys):
            self.pending[asset] = PendingOrder(fill_time, "buy", spend)
            return {"action": "buy", "pct": BUY_PCT}
        return HOLD


def main():
    bot = Bot()
    for raw in sys.stdin.buffer:
        try:
            candle = parse_candle(raw)
        except (ValueError, RecursionError):
            decision = HOLD
        else:
            decision = bot.decide(*candle)
        print(json.dumps(decision, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
