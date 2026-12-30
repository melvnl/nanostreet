import httpx
from conftest import load, make_chart

CHART = "yahoo.test/v8/finance/chart"
YAHOO_SEARCH = "yahoo.test/v1/finance/search"
GECKO_SEARCH = "gecko.test/api/v3/search"
NOT_FOUND = httpx.Response(404, json={"chart": {"result": None, "error": {"code": "Not Found"}}})


def test_brk_dot_b_is_found_although_yahoo_search_omits_it(api, upstream):
    upstream.on(YAHOO_SEARCH, load("yahoo_search_brk_dot_b.json"))
    upstream.on(f"{CHART}/BRK-B", make_chart("BRK-B", name="Berkshire Hathaway Inc."))
    upstream.on(GECKO_SEARCH, {"coins": []})

    body = api.get("/search", params={"q": "brk.b"}).json()

    # The options in the captured response are dropped; the ETF stays.
    assert [(r["provider_id"], r["symbol"]) for r in body["results"]] == [
        ("BRK-B", "BRK.B"),
        ("BRKC", "BRKC"),
    ]
    assert body["failures"] == []
    yahoo_requests = [r for r in upstream.requests if r.url.host == "yahoo.test"]
    assert all("Mozilla" in r.headers["user-agent"] for r in yahoo_requests)


def test_eth_returns_the_stock_and_the_coin_as_different_assets(api, upstream):
    upstream.on(YAHOO_SEARCH, load("yahoo_search_eth.json"))
    upstream.on(f"{CHART}/ETH", make_chart("ETH", name="Ether ETF", instrument_type="ETF"))
    upstream.on(
        GECKO_SEARCH,
        {
            "coins": [
                {"id": "ethereum", "name": "Ethereum", "symbol": "ETH", "market_cap_rank": 2},
                {"id": None, "name": "Broken row"},
            ]
        },
    )

    results = api.get("/search", params={"q": "eth"}).json()["results"]

    # Yahoo's own ETH-USD result is dropped: CoinGecko supplies coins.
    assert [(r["asset_type"], r["provider_id"], r["symbol"]) for r in results] == [
        ("stock", "ETH", "ETH"),
        ("crypto", "ethereum", "ETH"),
    ]
    assert results[0]["exchange"] == "NasdaqGS"
    assert results[1]["market_cap_rank"] == 2


def test_coins_sharing_a_symbol_can_be_told_apart(api, upstream):
    upstream.on(YAHOO_SEARCH, {"quotes": []})
    upstream.on(f"{CHART}/PEPE", NOT_FOUND)
    upstream.on(GECKO_SEARCH, load("coingecko_search_pepe.json"))

    body = api.get("/search", params={"q": "pepe"}).json()

    same_symbol = [r for r in body["results"] if r["symbol"] == "PEPE"]
    assert len(same_symbol) == 5
    assert len({r["provider_id"] for r in same_symbol}) == 5
    assert same_symbol[0]["provider_id"] == "pepe"
    # A 404 from the exact-symbol lookup means "no such stock", not "Yahoo failed".
    assert body["failures"] == []


def test_search_reports_the_failed_provider_and_keeps_the_other(api, upstream):
    upstream.on("yahoo.test/*", httpx.Response(429))
    upstream.on(GECKO_SEARCH, load("coingecko_search_pepe.json"))

    body = api.get("/search", params={"q": "pepe"}).json()

    assert body["results"][0]["provider_id"] == "pepe"
    assert [(f["provider"], f["reason"]) for f in body["failures"]] == [
        ("yahoo", "provider_rate_limited")
    ]
