# API quirks

Observed by calling the live APIs on 2026-12-30 (UTC). "Fixture" means the response is saved in `backend/tests/fixtures/upstream/`.

## Yahoo Finance

| # | What we observed | What the backend does |
|---|---|---|
| Y1 | The default `curl` and `python-httpx` User-Agents get 429. `Mozilla/5.0` gets 200. | Sends a browser User-Agent |
| Y2 | Searching `BRK.B` returns options and an ETF, not the share. Fixture. | Also looks up the exact symbol through the chart endpoint |
| Y3 | Searching `ETH` leaves out the `ETH` ETF. Fixture. | Same as Y2 |
| Y4 | The chart endpoint returns 404 for `BRK.B` and `BF.B`, and 200 for `BRK-B` and `BF-B`. | Converts a final `.A` or `.B` after 1 to 5 letters |
| Y5 | Dots also mark exchanges: `SHEL.L`, `7203.T`, `NPN.JO`. | Leaves every other dot alone |
| Y6 | With `range=5d`, `chartPreviousClose` is the close before the 5 days: 341.54 for AAPL, when the previous close was 343.40. Fixture. | Uses the daily bars. AAPL shows -0.96%, not -0.42% |
| Y7 | The latest daily close can be `null` while `regularMarketPrice` is present (`7203.T`). Fixture. | Takes the latest price from the metadata |
| Y8 | A US or Tokyo daily bar is stamped with the market's opening time, not its close. | Returns a stock's previous price with a date, not a time |
| Y9 | Some prices are in a hundredth of the currency: `GBp` (`SHEL.L`), `ZAc` (`NPN.JO`), `ILA` (`TEVA.TA`). | Returns Yahoo's currency code unchanged; the app shows `£38.865` with "Quoted as 3,886.50p" below |
| Y10 | Search mixes in futures, options, indices and crypto. | Keeps `EQUITY` and `ETF` |
| Y11 | `quotesCount=30` still returned 7 results. | Does not rely on it |
| Y12 | A delisted symbol (`TWTR`) and one that never existed give the same 404. | Reports `unknown_asset` when adding, `no_provider_data` for a saved item |

## CoinGecko

| # | What we observed | What the backend does |
|---|---|---|
| C1 | Five coins share the symbol `PEPE`. Fixture. | Identifies a coin by its CoinGecko id |
| C2 | `/coins/markets` leaves out unknown ids without an error. Fixture. | Treats an absent id as unknown |
| C3 | The sixth request in a quick series got 429 with `retry-after: 60`. | Prices all coins in one request, keeps answers for 30 seconds, and waits as long as `retry-after` says |
| C4 | `/coins/markets` returns 100 rows by default. | Asks for 250 |
| C5 | Default prices of tiny coins are rounded to 8 decimals: SHIB was `0.00000304` against `0.0000030433…` with `precision=full`. | Asks for `precision=full` |
| C6 | `price_change_24h` and `price_change_percentage_24h` can disagree in one response. In the fixture BTC is 0.92% by amount and 0.94% by percentage; about 35 minutes later both gave 0.73%. | Calculates the percentage from the two prices it returns |
| C7 | Times are in milliseconds in `market_chart` and ISO 8601 text in `/coins/markets`. Yahoo uses seconds. | Converts all of them to dated values |
| C8 | `market_chart` spacing depends on `days`: 5 minutes for 1 day, 1 hour for 2 days. The last point is the current price, off the grid. | Asks for 2 days and takes the point nearest 24 hours earlier, within 1 hour |
| C9 | Symbols are lower case in `/coins/markets` and upper case in `/search`. | Upper-cases them |
| C10 | Asking for the id `Bitcoin` returns the coin `bitcoin`. | Only the exact id is accepted. The app sends ids taken from search |

## Not observed live

The backend also handles these, tested only with fake responses: timeouts, slow byte-by-byte responses, 5xx errors, HTML with status 200, cut-off or corrupted answers, `NaN`, negative prices, and prices sent as text.
