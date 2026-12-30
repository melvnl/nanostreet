# ADR-0004: Price all coins with one `/coins/markets` request

Status: Accepted, 2026-12-30

## Context
The brief suggests `/coins/{id}/market_chart`, which takes one coin per request. CoinGecko returned 429 on the sixth request in a quick series (quirk C3), and E2 asks for 10 coins to open reliably.

## Decision
Use `/coins/markets` for all coins in a watchlist. If that endpoint returns 404, use `market_chart` for each coin, because the reviewers' fake upstream may serve only the endpoints named in the brief.

Other failures do not trigger the fallback: after a 429, ten more requests would make the rate limiting worse.

## Options considered
| Option | Why not |
|---|---|
| `market_chart` for every coin | 10 coins would need 10 requests |
| `/coins/markets` with no fallback | Every coin would lose its price if the fake lacks the endpoint |

## Consequences
- 10 coins need 1 request.
- The price 24 hours earlier is derived from `price_change_24h`, not observed. In the fallback it is a real data point.
- There are two code paths to test.
- A watchlist with more than 250 coins would show the extra coins without data.

## Revisit when
E2 adds caching.
