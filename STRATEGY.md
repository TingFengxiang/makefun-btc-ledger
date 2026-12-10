# Strategy

## Idea
Trade the trend, not the noise, and protect the downside. The score is
final BTC times (1 − worst drawdown), so a bot that churns or rides big
drawdowns loses twice: once in fees, once in the score multiplier. This bot
therefore trades rarely, sizes positions modestly, and stops out quickly.

## Signals (per asset: ETH, SOL, RAY, each quoted in BTC)
- Keep the close history of each asset and two fixed-point exponential
  moving averages: fast EMA6 and slow EMA24, seeded from the first close.
  All price math is integer math on pBTC; no floats touch money.
- **Buy** 25% of total holdings when EMA6 is above EMA24, the asset is not
  already held, fewer than 3 positions are open (counting pending buys),
  and estimated equity is not more than 8% below its running peak.
- **Sell** 100% of the position when EMA6 falls below EMA24, or when the
  close falls at least 5% below the entry fill price (stop-loss).
- Otherwise **hold**. In particular: no buy on the first candle (the EMAs
  start equal), no buy while in a drawdown brake, no re-buy of an asset
  already held.

## Execution and risk
- Orders fill at the open of the asset's next candle. The bot tracks a
  pending order per asset and only treats it as filled when the next line
  for that asset arrives exactly 15 minutes later; a later line means the
  order was rejected and the position state is unchanged.
- A buy spends 25% of total holdings; a sell closes the whole position.
  At most one open position per asset, at most 3 positions total, and
  pending buys reserve cash so the bot can never over-commit its BTC
  balance.
- The 0.3% fee per trade is why the bot waits for a clear EMA crossover
  instead of trading every candle: the momentum baseline trades 440
  times on the dev window and pays 0.23 BTC in fees; this bot trades
  57 times and pays 0.044 BTC.
- No lookahead: every decision uses only candles already received. No
  network, no randomness, no files read besides stdin. Two runs on the
  same candles give identical decisions.

## Dev-window results (practice window Dec 1–4 2026, official grade-local)
- This bot: final 0.9988 BTC, worst drawdown 6.40%, score 0.9348 BTC,
  57 trades, 0 rejected decisions.
- Momentum baseline: final 0.7880 BTC, worst drawdown 21.20%, score
  0.6209 BTC, 440 trades.
- Hold baseline: final 1.0000 BTC but 0 trades, so it fails the
  prize bar (an entry with no filled trade takes no prize).
