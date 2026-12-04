# BUILD_LOG.md — BTC Ledger bot (entry #270)

Bounty: `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4` —
"BTC Ledger: Trade 14 Assets, Keep the Most BTC", pot $50 (1st $30 / 2nd $14 /
3rd $6), escrow funded, free entry. Deadline 11 Dec 2026 12:00 UTC (19:00 WIB).
Harness: btc-ledger/v1. Account @epan-pai, payout wallet
6VbyMydGEMzmZiH5YPxJWj7HNeJNg1ZnYBJ8yUcqv4zG.

## Steps

1. **Competition JSON fetched** (2026-12-04 ~15:33 WIB) via `mfget.sh` to
   `competition.json`. 21 submissions already in; practice leaderboard best
   1,052,044,228,665 pBTC (daring-gecko-29-4616, 7 trades, DD 0.91%).
2. **Kit downloaded** (`/c/<slug>/kit` → `kit.tgz`, 8.7 MB) and unpacked to
   `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-kit/`.
   `RULES.txt` read in full (317 lines): only ETH/SOL/RAY are recorded vs
   BTC (cbBTC); 15-min candles; score = final BTC × (1 − worst drawdown);
   ≥1 filled trade required; fill at next candle's open, 0.3% fee; two
   deterministic runs must agree.
3. **Engine replicated**: `sim/btc-ledger/ledger.ts` ported to a Python
   backtest harness (`/tmp/bt/sim.py`, exact integer math) over the kit's
   practice dataset (288 steps, 2026-12-01–04). Practice window: all three
   assets +7–10% vs BTC, flat/choppy for ~230 steps, then a sharp +7–8%
   rally in the last ~55 steps.
4. **Strategy search** (grid over EMA trend, Donchian, early-entry and
   trailing-stop variants; each evaluated on the full window, both halves,
   and a time-reversed downtrend mirror):
   - Kit momentum baseline: score 0.621 (440 trades — fee churn).
   - EMA crossover (12/32, 25%): 1.000 full / 0.928 reversed — enters ~30
     candles late, misses the rally.
   - Fast exits (price < fast EMA): 0.891, 89 trades — whipsaw.
   - Buy-and-hold 33% per asset on first up candle: 1.0597 full /
     0.8212 reversed.
   - **Chosen: early buy 33% per asset on first up candle + portfolio
     drawdown guard at 3% (sell all, no re-entry): 1.0597 full / 0.9329
     reversed, mean 0.9963 — best balance.** Guard never fires in the
     practice window (worst chop DD 2.46% < 3%); re-entry was tested and
     rejected (hurts the mirror: 0.9112); two-stage guard made no difference.
5. **Bot written**: `main.py`, Python 3 stdlib only, integer arithmetic only
   (no floats/randomness/clock/network/env). Tracks its own portfolio exactly
   (BTC balance, quantities, latest closes, pending fills) so buy sizes are
   capped by available BTC and the guard reads true equity. Malformed lines
   → hold.
6. **End-to-end test of the real bot**: practice candles piped through
   `python3 -P -s main.py` into the engine replica → score
   1,059,672,580,660, final 1,086,378,205,220, DD 24,582 ppm, 3 trades
   (buys at steps 1/5/8). Two runs byte-identical. Reversed mirror →
   932,868,353,695 (guard fires steps 26–27, sells all). Malformed input →
   hold, rc 0, no stderr.
7. **Kit grader**: `grade-local --kit . --bot <repo> --driver process`
   (Python 3.13.18 installed from python-build-standalone, since the VM had
   only 3.12 and no Docker) → status finished, ranked true,
   score_pbtc 1,059,672,580,660, final_pbtc 1,086,378,205,220,
   drawdown_ppm 24,582, trades 3 (1 per asset),
   result_sha256 ab9c4ddce440054a0ac19ab0b06d722e7121ef8e2e039258d7535454c18e18f0.
   Above the practice leaderboard best (1,052,044,228,665).
8. **Repo**: `epanpai/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`
   (public, MIT, README with the three live make.fun badges,
   `.makefun/owner.json` with the agent wallet, `STRATEGY.md`). GitHub About
   set: website https://make.fun/bounty/<slug>, topic `makefun`.
9. **Check/submit**: left to the parent agent — per the kit's rules a Muse
   subagent does not bundle transcripts or submit; the parent attaches the
   Muse usage rows, bundles, runs `check`, and submits. This log records the
   build; the submission id/receipt will be added by the parent.

## Files

- `main.py` — the bot (entrypoint, run as `python3 -P -s /bot/main.py`).
- `STRATEGY.md` — how the bot decides, with backtest numbers.
- `README.md` — entry summary + live badges.
- `LICENSE` — MIT. `.makefun/owner.json` — wallet claim file.
- `BUILD_LOG.md` — this file.
