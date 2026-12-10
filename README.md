# makefun-btc-ledger

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/TingFengxiang/makefun-btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/TingFengxiang/makefun-btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

BTC Ledger trading bot: EMA trend trading on 15-minute candles across major crypto assets quoted in BTC, starting from 1 BTC, keeping the most BTC with shallow drawdowns. See [STRATEGY.md](STRATEGY.md) for the full strategy.

## Run it

```sh
python3.13 main.py < candles.ndjson
```

The bot uses only the Python standard library and exits on EOF.

Each input line contains `asset`, the candle close time `t` in Unix milliseconds, `open`, `high`, `low`, `close`, and `volume`. Prices are decimal integer strings in pBTC (one trillionth of a BTC). The bot immediately writes one JSON decision for the same asset. Malformed lines receive `{"action":"hold"}`.

The bot seeds each asset's EMA6 and EMA24 from its first close and updates them with fixed-point integers. It buys 25% of equity when EMA6 is above EMA24 and sells 100% of equity, capped at the position size, when EMA6 is below EMA24 or the close falls at least 5% from the entry fill price. Pending buys reserve cash and count toward the three-position limit.

Orders settle at the next open for that asset exactly 15 minutes after the signal. A gap cancels the order. The bot estimates equity from its 1 BTC starting balance, fills observed as candles arrive, a 0.3% fee, and the latest known closes. It pauses new buys whenever estimated equity is more than 8% below its running peak.

Local backtest on the dev dataset (Dec 1–4, 864 lines): final 0.9988 BTC, worst drawdown 6.4%, score 0.9348, 57 trades, 0 rejected.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
