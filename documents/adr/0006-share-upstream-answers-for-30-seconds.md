# ADR-0006: Share upstream answers for 30 seconds

Status: Accepted, 2026-12-31

## Context
A watchlist with 20 stocks and 10 coins needs 21 upstream requests: one per stock, one for all coins. Without a cache every open repeated them, and CoinGecko started answering 429 on the sixth quick open, which removed every coin price.

## Decision
`UpstreamClient` keeps each successful answer in memory for 30 seconds. CoinGecko marks its own prices as fresh for 30 seconds (`max-age=30`).

- Callers who ask for the same thing at the same time share one request.
- After a 429 with `retry-after`, the same request is not repeated until that time has passed, at most 60 seconds.
- Other failures are not remembered, so trying again asks the provider again.
- `UPSTREAM_CACHE_SECONDS` changes the time. `0` turns the cache off, which helps when switching a fake upstream between healthy and failing.

## Measured on 2026-12-31, live providers, 20 stocks and 10 coins

| Open | Requests before | Requests after |
|---|---|---|
| First | 21 | 21 |
| Immediate second | 21 | 0 |
| Three phones at once | 63, and all coins got 429 | 21 |

With Yahoo accepting connections but never answering, the list opened in 10.0 seconds: every stock showed `provider_timeout` and every coin had its price. That is two rounds of 10 requests with a 5-second limit.

## Options considered
| Option | Why not |
|---|---|
| Cache in SQLite | Survives a restart, but adds a table and cleanup for data that lives 30 seconds |
| Cache finished quotes per item | A failure for one item would need its own rules; caching answers keeps the services unchanged |
| Show old prices while a provider is down | The user would need to see that they are old. Worth adding later |

## Consequences
- A price can be up to 30 seconds older than the provider's. Its date is always shown.
- Pull to refresh within 30 seconds shows the same prices.
- An outage that starts within 30 seconds of a successful open is not visible until the answers expire.
- Each backend process has its own cache.

## Revisit when
The backend runs as more than one process.
