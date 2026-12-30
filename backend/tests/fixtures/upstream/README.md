# Captured upstream responses

Captured 2026-12-30 (UTC) from the live APIs.

| File | Request | What it showed |
|---|---|---|
| `yahoo_chart_aapl_5d.json` | `/v8/finance/chart/AAPL?range=5d&interval=1d` | `chartPreviousClose` is 341.54, the close before the 5-day range. The previous trading day's close is 343.40. |
| `yahoo_chart_7203t_null_latest_close.json` | `/v8/finance/chart/7203.T?range=5d&interval=1d` | The latest daily close is `null` while `regularMarketPrice` is 3627 JPY. |
| `yahoo_search_brk_dot_b.json` | `/v1/finance/search?q=BRK.B` | Returns options and an ETF, not `BRK-B`. |
| `yahoo_search_eth.json` | `/v1/finance/search?q=ETH` | Omits the `ETH` ETF. |
| `coingecko_search_pepe.json` | `/search?query=pepe` | Five coins share the symbol `PEPE`. |
| `coingecko_markets_unknown_id_omitted.json` | `/coins/markets?vs_currency=usd&ids=bitcoin,ethereum,pepe,shiba-inu,nosuchcoinzzz` | The unknown id is omitted without an error. |
