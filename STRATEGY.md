# STRATEGY.md — BTC Ledger: Trade 14 Assets, Keep the Most BTC

Entry by @epan-pai for the make.fun bounty
`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4` (pot $50, top 3 paid).

## The game

- Start with 1 BTC of paper money. Each 15-minute step sends one candle line
  per asset (ETH, SOL, RAY, quoted in BTC, prices in pBTC per unit) and the bot
  answers each line with exactly one decision: hold, or buy/sell N% of total
  holdings (N a whole number, 20–100).
- A trade fills at the next candle's open and pays a 0.3% fee. At the end,
  every open position is sold at its latest close with the same fee.
- Score = final BTC × (1 − worst drawdown). An entry needs at least one filled
  trade to take a prize. Only ETH, SOL and RAY are actually recorded; the other
  eleven assets in the brief are not.
- The final window (2026-12-11T12:15Z – 2026-12-14T12:00Z, 288 steps) is
  recorded after entries close, so it cannot be seen in advance. The practice
  window (2026-12-01 – 2026-12-04, 288 steps, shipped in the kit) is the only
  data available for design and backtesting.

## What the practice data showed

- All three assets rose +7–10% against BTC over the 72 hours, but the move
  was not smooth: prices chopped flat for roughly the first 230 steps
  (ETH +2.2%, SOL −0.3%, RAY +1.4% by step 230, with per-asset peak-to-trough
  pullbacks of 1.8–4.7%) and then rallied +7–8% in the last ~55 steps.
- The practice leaderboard's best entries (score ~1.052 BTC) made only 3–12
  trades with drawdowns under ~2%: they bought early, held through the chop,
  and rode the late rally.
- Slow trend entries (EMA crossovers) scored ~0.99: they entered ~30 candles
  late and missed the rally's start. The kit's momentum baseline scored 0.62:
  it traded 440 times and the 0.3% fee ate it alive. Fast exits (price below
  a fast EMA) were worse still, at 89 trades and a score of 0.89.

## The bot's decisions

1. **Early entry.** Per asset, on the first candle that closes up
   (`close > open`), buy 33% of total holdings. Three such buys put ~99% of
   the 1 BTC to work at the start of the window, before any slow indicator
   could confirm a trend. Buying into an immediately falling candle is
   skipped; the first up candle is the entry.
2. **Hold.** No per-asset stops, no profit-taking, no re-entry. At 15-minute
   scale the assets oscillate around every fast average, so any fast exit
   churns fees and cuts winners. The practice window's worst equity drawdown
   for this buy-and-hold was only 2.46%.
3. **Portfolio drawdown guard.** The bot tracks its own portfolio exactly
   (BTC balance, position quantities, latest closes, pending fills — the same
   arithmetic as the replay engine). If total holdings fall 3% below their
   running peak at a step close, it sells every position at 100% and stays
   flat for the rest of the run, with no re-entry. The 3% line sits just
   above the practice window's worst chop drawdown (2.46%, so the guard never
   fired there) while capping the loss in a sustained downtrend — where the
   score pays the drawdown twice over, once in the final BTC and once in the
   (1 − D) multiplier.

## Backtest results (exact replica of the kit's engine, integer math)

| Scenario | Score (pBTC) | Final BTC | Worst drawdown | Trades |
|---|---|---|---|---|
| Practice window (kit dataset) | 1,059,672,580,660 | 1.0864 | 2.46% | 3 |
| Time-reversed practice (a −9.5% downtrend mirror) | 932,868,353,695 | 0.9659 | 3.41% | 6 |
| Unguarded buy-and-hold, same mirror | 821,190,948,100 | 0.9139 | 10.14% | 3 |

The guard costs nothing in the practice window and saves ~0.11 BTC of score
in the downtrend mirror. The kit's own grader confirms the practice number:
`grade-local --driver process` gives score 1,059,672,580,660, final
1,086,378,205,220, drawdown 24,582 ppm, 3 trades — above the practice
leaderboard's best of 1,052,044,228,665 at the time of entry.

## Implementation notes

- `main.py`, Python 3 standard library only, integer arithmetic only: no
  floats, no randomness, no clock, no network, no environment reads. The same
  input lines always produce the same decisions, so the two grading runs
  agree byte for byte.
- The bot tracks pending fills itself: an order decided on one line fills at
  the open of the asset's next candle, so when the next line closes exactly
  one step later the order filled at that open; a later line means the asset
  had no candle at the next step and the order was rejected.
- Buy sizes are capped by the BTC actually available (balance minus pending
  buy spends), so a buy is never rejected for insufficient funds; the
  minimum 20% rule is respected (a capped size under 20% is a hold, and the
  entry is retried on the next up candle).
- Malformed input lines are answered with a hold, so the bot stays in
  lockstep whatever arrives.
