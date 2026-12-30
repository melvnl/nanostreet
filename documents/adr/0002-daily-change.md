# ADR-0002: Define daily change separately for stocks and crypto

Status: Accepted, 2026-12-30

## Context
Stocks trade in sessions. Crypto never closes. Yahoo's ready-made field gives the wrong day (quirk Y6), and CoinGecko's percentage can disagree with its own prices (C6).

## Decision
- **Stock:** latest price against the close of the previous trading day, using dates in the exchange's timezone.
- **Crypto:** latest price against the price 24 hours earlier.
- If the previous price is missing, there is no daily change. An older price is never used instead.
- The response includes both prices, their dates and `change_basis`, so the percentage can be checked.

## Options considered
| Option | Why not |
|---|---|
| Yahoo's `chartPreviousClose` | With `range=5d` it is the close before the 5 days |
| CoinGecko's `price_change_percentage_24h` | Can disagree with the prices shown beside it |
| Crypto change since midnight UTC | Would be near zero shortly after midnight |

## Consequences: where this can mislead
- At a weekend, a stock's change is from the last session, so the date must be visible.
- Sorting mixes two definitions: a session for stocks, 24 hours for coins.
- If Yahoo leaves out a trading day entirely, it looks like a holiday. The returned date shows which day was used.

## Revisit when
The product needs pre-market or after-hours prices.
