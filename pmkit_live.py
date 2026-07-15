#!/usr/bin/env python3
"""
pmkit_live — live decision-engine demo (read-only, no keys, no trading)

Streams real BTC spot from Binance, tracks the current 5-minute up/down window
(strike = spot at the window open), and every few seconds prints the bot's
trade decision: the digital-option fair value P(UP) via N(d2), and whether the
edge clears the ~2% taker fee at representative market prices.

This is the *decision engine* of a real prediction-market bot, running live on
real data — safe to screen-record: no wallet, no keys, no orders placed.

Run:  python3 pmkit_live.py             (Ctrl-C to stop)
      python3 pmkit_live.py --ticks 20  (stop after 20 ticks)
"""
import json, urllib.request, math, time, argparse

WIN = 300          # 5-minute windows
VOL = 1.0e-4       # illustrative per-sqrt-second volatility
FEE = 0.02         # taker fee
MKT_PRICES = (0.50, 0.45)   # representative 'UP' market prices to test the edge at


def _get(u):
    return json.loads(urllib.request.urlopen(
        urllib.request.Request(u, headers={"User-Agent": "pmkit/0.1"}), timeout=10).read())


def spot(sym="BTCUSDT"):
    return float(_get(f"https://api.binance.com/api/v3/ticker/price?symbol={sym}")["price"])


def fair(S, K, tau, sig):
    """P(spot_T > strike) under zero-drift GBM = N( ln(S/K) / (sig*sqrt(tau)) )."""
    if tau <= 0 or sig <= 0:
        return None
    return 0.5 * (1 + math.erf((math.log(S / K) / (sig * math.sqrt(tau))) / math.sqrt(2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticks", type=int, default=0, help="stop after N ticks (0 = run forever)")
    a = ap.parse_args()
    print("pmkit_live — BTC up/down decision engine (live · read-only · no trading)\n")
    K = None
    win_id = None
    n = 0
    while True:
        now = time.time()
        wid = int(now // WIN)
        S = spot()
        if wid != win_id:                      # new window: strike fixed at the open
            win_id, K = wid, S
            print(f"--- new 5m window · strike {K:,.0f} ---")
        tau = (win_id + 1) * WIN - now
        f = fair(S, K, tau, VOL)
        if f is not None:
            line = f"[{time.strftime('%H:%M:%S')}] BTC={S:,.0f} Δ{S - K:+5.0f} τ={tau:3.0f}s  P(UP)={f:.3f}"
            for mp in MKT_PRICES:              # would we trade if UP were priced here?
                edge = (f - mp) - FEE
                line += f"   | UP@{mp:.2f} → {edge * 100:+.1f}c {'BUY' if edge > 0 else 'skip'}"
            print(line)
        n += 1
        if a.ticks and n >= a.ticks:
            break
        time.sleep(3)


if __name__ == "__main__":
    main()
