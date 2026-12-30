# ADR-0001: Identify an asset by its type and provider id

Status: Accepted, 2026-12-30

## Context
`ETH` is both a coin and an ETF, and five coins use the symbol `PEPE` (quirk C1).

## Decision
An asset is `asset_type` plus `provider_id`: `stock:BRK-B`, `crypto:ethereum`. SQLite enforces that the pair is unique within a watchlist. The symbol and name are saved for display only.

## Options considered
| Option | Why not |
|---|---|
| Symbol | Not unique, even among coins |
| Type and symbol | Five coins would still be `crypto:PEPE` |

## Consequences
- `BRK.B` and `BRK-B` are one asset, because both become the Yahoo symbol `BRK-B`.
- One company on two exchanges (`AAPL`, `AAPL.TO`) counts as two assets.
- If a provider renames an id, the saved item stops getting prices and shows `no_provider_data`.

## Revisit when
A second stock or crypto provider is added.
