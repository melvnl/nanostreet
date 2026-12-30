# ADR-0005: Accept a reorder only if it lists exactly the current items

Status: Accepted, 2026-12-30

## Context
Two phones can edit one watchlist. A reorder sent from an old list could drop an item or bring back a removed one.

## Decision
The app sends every item id in the new order. The backend compares them with the saved items and updates the positions in one transaction that takes the write lock first. A missing, extra or repeated id returns 409 `order_mismatch` and changes nothing. Item ids are never reused.

## Options considered
| Option | Why not |
|---|---|
| Accept the list and merge differences | The user would get an order nobody chose |
| A version number on each watchlist | Also catches two reorders of the same items, but adds state to every write |

## Consequences
- The app must handle 409 by reloading the watchlist.
- If two phones reorder the same items, the last save wins. No item is lost.

## Revisit when
Silently replacing another phone's order becomes a real complaint.
