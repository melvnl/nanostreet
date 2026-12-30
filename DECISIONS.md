# Decisions

I called the real APIs before choosing. More detail is in `documents/`.

## What identifies an asset

The asset type plus the provider's own id, for example `stock:BRK-B` or `crypto:ethereum`. A symbol is not enough: `ETH` is both a coin and an ETF, and five different coins use `PEPE`. ETFs count as stocks.

## Daily change

- Stocks: latest price against the previous trading day's close, in the exchange's timezone.
- Crypto: latest price against 24 hours earlier, because crypto never closes.

I don't use Yahoo's `chartPreviousClose`: for AAPL it gave -0.42% when the real change was -0.96%.

This can mislead a user in two ways. At a weekend, a stock still shows the change from its last session. Sorting also mixes trading sessions with 24-hour windows. The response dates both prices.

## Other choices the brief left open

| Case | What happens | Why |
|---|---|---|
| A provider is down | Every item stays, with a reason | An outage is not an empty list |
| Adding in an outage | 503, not "unknown asset" | We can't tell whether it exists |
| No previous close | No daily change | An older one spans several days |
| No change to sort by | Item goes last | Unknown is not zero |
| Reorder of an old list | 409, nothing is saved | An item could vanish or return |
| `BRK.B` | Sent to Yahoo as `BRK-B` | Yahoo returns 404 for `BRK.B` |
| `SHEL.L` is priced in `GBp` (pence) | App shows £38.865, then 3,886.50p | I didn't know what `GBp` meant |

## Upstream requests (E2)

Measured with 20 stocks and 10 coins on the live APIs:

- First open: 21 requests, one per stock and one for all coins.
- Immediate second open: 0, or 21 without my 30-second cache.

Without it, CoinGecko refused us on the sixth quick open. The cost: prices can be 30 seconds old.

## What AI got wrong

- On my iPhone I searched for `BRK-A`, which was already in my watchlist, and the button still said "Add". AI had built the search screen to remember only what I added during that visit (`8d0fcee`).
- I saw our backend's address on the error screen in a screenshot. I think that is very bad practice, even in a test app. Users can't do anything with it, attackers learn where to look, and test code often ends up in production. Users now get a plain message, and only the development log has the details (`e129510`).
- My review agent found that `httpx` applies the 5-second timeout to each read, so a very slow provider held the watchlist for 20 seconds. It now covers the whole request (`b24129d`).

## What I skipped, and what I would do next

1. Show saved items at once and fill in prices later. If Yahoo hangs, 20 stocks take 10 seconds.
2. Show the last known price, marked as old, during an outage.
3. Test on Android. I only used an iPhone.

## Out of scope

Login, deployment, live streaming prices, charts, renaming watchlists and pixel-perfect design.
