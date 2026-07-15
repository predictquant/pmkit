# pmkit — Prediction-Market Toolkit

A tiny, **dependency-free, read-only** toolkit for Polymarket-style prediction markets.
It demonstrates the core building blocks of an automated prediction-market trading
stack — with **no API keys, no wallet, and no real orders**.

```bash
python3 pmkit.py          # snapshot: live markets, TRUE depth, fair-value/edge
python3 pmkit_live.py     # streaming: the bot's decision engine, live (Ctrl-C to stop)
```

## Architecture (the bot this comes from)

```
Binance spot (WS) ┐
                  ├─► fair-value model  ─► net-edge-after-fee ─► risk sizing ─► EIP-712 sign ─► on-chain execute + settle
venue order book ─┘   (digital / N(d2))     (fee wall filter)    (% bankroll,   (Web3)          (Conditional Tokens)
                                                                  brakes)
```
`pmkit.py` / `pmkit_live.py` here are the **read-only left half** (feed → model →
edge decision); the signing + on-chain execution half is what I build per-client.

## What it does

1. **Live markets** — pulls active markets from the public Gamma API.
2. **True order-book depth** — measures the real dollars you can trade against
   within 2¢ of the best price. Most tools trust the exchange's headline
   `liquidity` field; on real markets that number routinely **overstates
   tradeable depth by ~100×**. This tool shows the difference.
3. **Digital-option fair value** — an `N(d2)` fair value for a crypto up/down
   market and the **net edge after the taker fee**, so you can see whether a
   "probability difference" is actually tradeable or gets eaten by the fee.

## Why this exists

This is the sanitized, read-only core of a system I **built and ran with real
money**: a WS-event-driven prediction-market taker — live spot + venue order
book → fair-value model → net-edge-after-fee filter → EIP-712 order signing →
on-chain execution and settlement, with %-of-bankroll sizing and drawdown /
loss-streak risk brakes.

The honest lesson baked into this toolkit: on BTC 5m/15m prediction markets, the
**taker fee is usually larger than the mispricing edge**, and naive
market-makers get adversely selected by one-sided retail flow. Knowing *which*
strategies clear the fee — and which quietly bleed — is worth more than the code
itself.

## What I build

- **Prediction-market / crypto trading bots** — event-driven, on-chain execution,
  configurable risk sizing, drawdown & kill-switch controls, 24/7 colocated.
- **Data & monitoring** — live markets, order books, *true* depth, cross-venue
  odds/price comparison.
- **Full dApp builds** — I've shipped a non-custodial P2P exchange end-to-end
  (Solidity contracts + off-chain matching relayer + optimistic-oracle resolver,
  fully tested).

Stack: Python, Web3.py / Ethers, EIP-712, Conditional Tokens (CTF), WebSocket
feeds, on-chain settlement.

**Building a Polymarket / predict.fun bot, a depth/odds monitor, or an arb/MM
system?** Tell me your target markets and I'll show you the real fee/depth/edge
math on the first call — with a live screen-share of an existing bot placing
on-chain orders.

**Contact:** open a [GitHub issue](https://github.com/predictquant/pmkit/issues) on this repo, or [hire me on Upwork](https://www.upwork.com/freelancers/~0196dc3c731a5b2ab1).

## License

MIT — use it, learn from it, no warranty.
