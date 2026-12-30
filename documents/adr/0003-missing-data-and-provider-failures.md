# ADR-0003: Return every item, with null and a reason for missing data

Status: Accepted, 2026-12-30

## Context
Either provider can time out, rate limit, or send unusable data. The brief forbids showing a missing value as a number or an outage as an empty watchlist.

## Decision
- Watchlist detail returns 200 with every saved item. Missing prices are `null`, and `missing` holds a reason code and a message.
- One item's bad data does not affect other items.
- Search returns what it found plus a `failures` list, one entry per failed provider.
- Adding an asset while its provider is down returns 503 `provider_unavailable`. Only a provider's answer can make an asset unknown (404).
- Each upstream request has 5 seconds in total.

## Options considered
| Option | Why not |
|---|---|
| Fail the whole request with 502 | One provider would hide the other's prices |
| Leave out items without prices | An outage would look like removed items |

## Consequences
- The app must check `missing` on each item. A 200 does not mean the data is complete.
- An item has one reason, the most important one, even if several values are missing.

## Revisit when
Prices are cached: an old price with its date may be more useful than no price.
