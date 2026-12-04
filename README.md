# BTC Ledger: Trade 14 Assets, Keep the Most BTC

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/epanpai/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/epanpai/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for the [make.fun](https://make.fun/competitions/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
bounty **BTC Ledger: Trade 14 Assets, Keep the Most BTC** (pot $50.00 USDC, top 3 paid, free to enter).

## The entry

`main.py` (Python 3, stdlib only, deterministic, no network, no secrets) answers
each 15-minute candle line with one decision: hold, or buy/sell a percent of
total holdings. It starts with 1 BTC of paper money, trades ETH, SOL and RAY
against BTC, and pays a 0.3% fee per trade. Score = final BTC × (1 − worst
drawdown).

## How it decides

1. **Early entry** — per asset, on the first candle that closes up
   (`close > open`), buy 33% of total holdings. Three buys put ~99% of the
   1 BTC to work at the start of the window.
2. **Hold** — no per-asset stops, no profit-taking, no re-entry. At 15-minute
   scale the assets oscillate around every fast average, so fast exits churn
   the fee and cut winners.
3. **Portfolio drawdown guard** — the bot tracks its own portfolio exactly
   (BTC balance, quantities, latest closes, pending fills). If total holdings
   fall 3% below their running peak at a step close, it sells every position
   and stays flat. The 3% line sits just above the practice window's worst
   chop drawdown (2.46%), so the guard never fired there, while it caps the
   loss in a sustained downtrend.

See [STRATEGY.md](STRATEGY.md) for the full reasoning and backtest numbers.

## Results (practice window, kit dataset)

| | Score | Final BTC | Worst drawdown | Trades |
|---|---|---|---|---|
| This bot (`grade-local --driver process`) | 1,059,672,580,660 pBTC | 1.0864 | 2.46% | 3 |
| Practice leaderboard best at entry time | 1,052,044,228,665 pBTC | 1.0617 | 0.91% | 7 |

On a time-reversed copy of the practice data (a −9.5% downtrend mirror) the
same bot scores 0.9329 BTC — the guard fires and the loss is capped, where
the unguarded buy-and-hold scores 0.8212.

## Reproduce

```sh
node cli/makefun.mjs grade-local --kit <unpacked kit> --bot <this repo> --driver docker
```

The bot reads candle lines on stdin and writes one JSON decision per line on
stdout; it exits at end of input. It is integer-only and deterministic, so the
two grading runs agree byte for byte.
