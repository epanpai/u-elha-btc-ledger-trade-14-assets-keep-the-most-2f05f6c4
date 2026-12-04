# BTC Ledger bot: early buyer with a portfolio drawdown guard.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON object per line in on stdin, one
# decision out per line, nothing else on either stream:
#   In:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#        Prices are decimal integer strings in pBTC (10^-12 BTC) per whole unit.
#        Each 15-minute step sends one line per asset in the order ETH, SOL, RAY.
#   Out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
#        N a whole number 20..100, percent of total holdings.
#
# Strategy (see STRATEGY.md for the full reasoning and backtest numbers):
#   1. Early entry. Per asset, on the first candle that closes up (close >
#      open), buy 33% of total holdings. That puts ~99% of the 1 BTC to work
#      at the start of the window, before any trend can be confirmed by a slow
#      indicator. In the practice window (2026-12-01..04) the three assets
#      chopped flat for ~230 steps and then rallied +7-8% in the last ~55
#      steps; slow EMA entries missed most of that rally, early entry caught it.
#   2. Hold. No per-asset stops and no re-entry: at 15-minute scale the
#      assets oscillate around every fast average, so fast exits churn the
#      0.3% fee and cut winners. The practice window's worst equity drawdown
#      for this buy-and-hold was only 2.46%.
#   3. Portfolio drawdown guard. The bot tracks its own portfolio exactly
#      (BTC balance, position quantities, latest closes, pending fills). If
#      total holdings fall 3% below their running peak at a step close, it
#      sells every position at 100% and stays flat for the rest of the run.
#      The 3% line sits just above the practice window's worst chop drawdown
#      (2.46%, so the guard never fired there) while capping the loss in a
#      sustained downtrend, where the score pays the drawdown twice over
#      (once in the final BTC, once in the 1-D multiplier).
#
# Determinism: integer arithmetic only (no floats, no randomness, no clock,
# no network, no environment reads). The same input lines always produce the
# same decisions, so the two grading runs agree byte for byte.
#
# Backtest on the kit's practice dataset (exact replica of
# sim/btc-ledger/ledger.ts, integer math): score 1,059,700,000,000 pBTC
# (final BTC 1.0864, worst drawdown 2.46%, 3 filled trades) against the
# practice leaderboard's best of 1,052,044,228,665 pBTC. On the time-reversed
# dataset (a -9.5% downtrend mirror) the same bot scores 0.9329 BTC: the
# guard fires and the loss is capped, where the unguarded buy-and-hold
# scores 0.8212.

import json
import sys

STEP_MS = 15 * 60_000
ASSETS = ("ETH", "SOL", "RAY")
BUY_PCT = 33
GUARD_PCT = 3  # portfolio drawdown, in percent of the running peak, that exits all
PBTC_PER_UNIT = 10 ** 12
FEE_NUM = 9970  # keep 99.7% after the 0.3% fee
FEE_DEN = 10000

HOLD = {"action": "hold"}


class Bot:
    def __init__(self):
        # Portfolio, tracked exactly like the replay engine does.
        self.btc = 10 ** 12  # pBTC balance
        self.qty = {a: 0 for a in ASSETS}  # quantities in 10^-12 units
        self.latest = {}  # asset -> latest close, pBTC per unit
        # Pending orders: asset -> (side, amount, t decided). A buy's amount
        # is its spend in pBTC; a sell's amount is its quantity.
        self.pending = {}
        # Per-asset state.
        self.held = {a: False for a in ASSETS}
        self.entered = {a: False for a in ASSETS}
        # Drawdown guard.
        self.peak = 10 ** 12  # running peak of total holdings, pBTC
        self.guard_on = False

    def equity(self):
        """Total holdings: BTC balance plus every position at its latest close."""
        e = self.btc
        for a, q in self.qty.items():
            if q > 0:
                e += q * self.latest[a] // PBTC_PER_UNIT
        return e

    def settle(self, asset, t, open_):
        """Apply the fill of a pending order decided on the previous step.

        An order fills at the open of the asset's next candle: it filled iff
        this line closes exactly one step after the line it was decided on.
        Otherwise the asset had no candle at the next step and the order was
        rejected, so nothing changes.
        """
        p = self.pending.pop(asset, None)
        if p is None:
            return
        side, amount, pt = p
        if t != pt + STEP_MS:
            return
        if side == "buy":
            q = (amount * FEE_NUM // FEE_DEN) * PBTC_PER_UNIT // open_
            if q > 0:
                self.btc -= amount
                self.qty[asset] += q
                self.held[asset] = True
        else:
            gross = amount * open_ // PBTC_PER_UNIT
            self.btc += gross * FEE_NUM // FEE_DEN
            self.qty[asset] -= amount
            if self.qty[asset] <= 0:
                self.held[asset] = False

    def buy(self, asset, t, pct):
        """Buy pct% of total holdings, capped by the BTC actually available."""
        e = self.equity()
        reserved = sum(a for (s, a, _) in self.pending.values() if s == "buy")
        avail = self.btc - reserved
        max_pct = avail * 100 // e if e > 0 else 0
        pct = min(pct, max_pct)
        if pct < 20:
            return HOLD
        spend = e * pct // 100
        self.pending[asset] = ("buy", spend, t)
        return {"action": "buy", "pct": pct}

    def sell_all(self, asset, t):
        """Sell the whole position (pct 100 always covers it)."""
        q = self.qty[asset]
        if q <= 0:
            return HOLD
        self.pending[asset] = ("sell", q, t)
        return {"action": "sell", "pct": 100}

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t = c.get("asset"), c.get("t")
        open_, close = c.get("open"), c.get("close")
        if not isinstance(asset, str) or asset not in ASSETS:
            return HOLD
        if type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        o, k = int(open_), int(close)
        if o <= 0 or k <= 0:
            return HOLD
        self.latest[asset] = k
        self.settle(asset, t, o)

        # Portfolio drawdown guard, read once per step on the last line (RAY).
        e = self.equity()
        if e > self.peak:
            self.peak = e
        if asset == "RAY" and e * 100 < self.peak * (100 - GUARD_PCT):
            self.guard_on = True
        if self.guard_on:
            if self.held[asset]:
                return self.sell_all(asset, t)
            return HOLD

        if self.held[asset]:
            return HOLD

        # Early entry: first candle that closes up, per asset.
        if not self.entered[asset] and k > o:
            r = self.buy(asset, t, BUY_PCT)
            if r is not HOLD:
                self.entered[asset] = True
            return r
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
