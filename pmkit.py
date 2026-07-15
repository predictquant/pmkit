#!/usr/bin/env python3
"""
pmkit — Prediction-Market Toolkit (public demo)

A tiny, dependency-free, read-only toolkit for Polymarket-style prediction
markets. It shows the core pieces of an automated prediction-market trading
stack, without any keys, wallet, or real orders:

  1. list live markets            (public Gamma API)
  2. measure TRUE order-book depth (not the misleading headline "liquidity")
  3. digital-option fair value     N(d2)  +  net-edge-after-fee signal

Author's note: I built and ran a live version of this pipeline — with WS feeds,
EIP-712 order signing and on-chain settlement — with real money. This repo is
the sanitized, read-only core, meant as a portfolio piece.

Run:  python3 pmkit.py            (Python 3.8+, standard library only)
"""
import json, urllib.request, math


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "pmkit/0.1"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


# ── 1. live markets ────────────────────────────────────────────────────────
def top_markets(limit=30):
    ms = _get("https://gamma-api.polymarket.com/markets"
              f"?active=true&closed=false&order=volume24hr&ascending=false&limit={limit}")
    return [m for m in ms if m.get("clobTokenIds")]


# ── 2. true order-book depth ───────────────────────────────────────────────
def true_depth(clob_token_id, within=0.02):
    """Real $ you can actually take within `within` of the best price — the
    number that matters. The exchange's headline 'liquidity' field is often
    100x larger than what you can really trade against."""
    b = _get(f"https://clob.polymarket.com/book?token_id={clob_token_id}")
    asks = [(float(a["price"]), float(a["size"])) for a in b.get("asks", [])]
    bids = [(float(x["price"]), float(x["size"])) for x in b.get("bids", [])]
    if not asks or not bids:
        return None
    best_ask = min(p for p, _ in asks)
    best_bid = max(p for p, _ in bids)
    depth_usd = sum(s * p for p, s in asks if p <= best_ask + within)
    return {"best_ask": best_ask, "best_bid": best_bid,
            "spread": round(best_ask - best_bid, 4),
            "depth_usd": round(depth_usd, 2)}


# ── 3. digital-option fair value ───────────────────────────────────────────
def _norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def digital_fair(spot, strike, tau_sec, vol_per_sqrt_sec):
    """P(spot_T > strike) under zero-drift GBM = N( ln(S/K) / (sig*sqrt(tau)) ).
    i.e. the probability the 'UP' side of a crypto up/down market wins."""
    if tau_sec <= 0 or vol_per_sqrt_sec <= 0 or spot <= 0 or strike <= 0:
        return None
    return _norm_cdf(math.log(spot / strike) / (vol_per_sqrt_sec * math.sqrt(tau_sec)))


def net_edge(fair, market_price, fee=0.02):
    """Edge after the taker fee. Positive on the UP side => UP is underpriced."""
    return round((fair - market_price) - fee, 4)


def binance_spot(symbol="BTCUSDT"):
    d = _get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")
    return float(d["price"])


# ── demo ───────────────────────────────────────────────────────────────────
def demo():
    print("=== pmkit — prediction-market toolkit (read-only, no keys) ===\n")

    print("[1] Live markets + TRUE tradeable depth vs the headline number")
    print(f"    {'market':44} {'ask':>4} {'spread':>6} {'real 2c depth':>13} {'headline liq':>13}")
    for m in top_markets(30)[:8]:
        try:
            tok = json.loads(m["clobTokenIds"])[0]
        except Exception:
            continue
        d = true_depth(tok)
        if not d:
            continue
        print(f"    {(m.get('question') or '')[:44]:44} {d['best_ask']:4.2f} "
              f"{d['spread'] * 100:4.1f}c ${d['depth_usd']:>11,.0f} ${float(m.get('liquidity') or 0):>11,.0f}")
    print("    ^ headline 'liquidity' routinely overstates real tradeable depth — often ~100x.\n")

    print("[2] Digital-option fair value vs market price (BTC up/down)")
    spot = binance_spot()
    strike, tau, vol = spot, 120, 1.0e-4     # at-the-money, 2 min left, illustrative vol
    fair = digital_fair(spot, strike, tau, vol)
    mkt = 0.50                                # what the market asks for 'UP'
    edge = net_edge(fair, mkt)
    print(f"    BTC spot={spot:,.0f}  strike={strike:,.0f}  {tau}s left")
    print(f"    model P(UP wins)={fair:.3f}   market(UP)={mkt:.2f}   "
          f"net edge after 2% fee = {edge * 100:+.2f}c  "
          f"[{'TRADEABLE' if edge > 0 else 'no edge — fee wall'}]")
    print("\n    Honest note: on real BTC 5m/15m markets the ~2% taker fee is usually")
    print("    larger than this edge. Surfacing that *before* deploying capital is the point.")


if __name__ == "__main__":
    demo()
