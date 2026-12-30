import copy
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from conftest import load

AAPL = "yahoo.test/v8/finance/chart/AAPL"
MARKETS = "gecko.test/api/v3/coins/markets"
HISTORY = "gecko.test/api/v3/coins/{}/market_chart"


def quotes(api, watchlist_id):
    """Quotes by symbol, after checking that every saved item came back in order."""
    response = api.get(f"/watchlists/{watchlist_id}")
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [i["symbol"] for i in items] == ["AAPL", "7203.T", "BTC", "PEPE"]
    assert all(i["name"] for i in items)
    return {i["symbol"]: i["quote"] for i in items}


def assert_no_prices(quote, reason):
    assert quote["latest_price"] is None
    assert quote["previous_price"] is None
    assert quote["change_percent"] is None
    assert quote["missing"]["reason"] == reason
    assert quote["missing"]["message"]


def test_stock_change_is_measured_from_the_previous_trading_day(api, saved_list):
    result = quotes(api, saved_list)

    # chartPreviousClose would give -0.42%.
    aapl = result["AAPL"]
    assert aapl["change_percent"] == pytest.approx(-0.964, abs=0.001)
    assert aapl["previous_price"] == pytest.approx(343.40)
    assert aapl["latest_price_at"] == "2026-12-30T11:47:06-05:00"
    assert aapl["previous_close_date"] == "2026-12-29"
    assert (aapl["currency"], aapl["change_basis"]) == ("USD", "previous_close")
    assert aapl["missing"] is None

    # Today's bar has a null close, but the latest price comes from the metadata.
    toyota = result["7203.T"]
    assert toyota["change_percent"] == pytest.approx(2.054, abs=0.001)
    assert toyota["previous_close_date"] == "2026-12-29"
    assert toyota["currency"] == "JPY"


def test_a_null_previous_close_is_not_replaced_by_an_older_one(api, upstream, saved_list):
    chart = load("yahoo_chart_aapl_5d.json")
    chart["chart"]["result"][0]["meta"]["currency"] = "GBp"
    chart["chart"]["result"][0]["indicators"]["quote"][0]["close"][-2] = None
    upstream.on(AAPL, chart)

    aapl = quotes(api, saved_list)["AAPL"]

    assert (aapl["latest_price"], aapl["currency"]) == (340.09, "GBp")  # pence, not pounds
    assert aapl["previous_price"] is None
    assert aapl["previous_close_date"] is None
    assert aapl["change_percent"] is None
    assert aapl["missing"]["reason"] == "previous_price_missing"


def test_trading_dates_use_the_exchange_timezone(api, upstream, saved_list):
    """Sydney opens at 23:00 UTC, so one session spans two UTC dates."""
    chart = load("yahoo_chart_aapl_5d.json")
    result = chart["chart"]["result"][0]

    def utc(day, hour):
        return int(datetime(2026, 12, day, hour, tzinfo=UTC).timestamp())

    result["meta"].update(
        exchangeTimezoneName="Australia/Sydney",
        currency="AUD",
        regularMarketPrice=110,
        regularMarketTime=utc(30, 2),
    )
    result["timestamp"] = [utc(27, 23), utc(28, 23), utc(29, 23)]
    result["indicators"]["quote"][0]["close"] = [50, 100, 109]
    upstream.on(AAPL, chart)

    aapl = quotes(api, saved_list)["AAPL"]

    assert aapl["previous_price"] == 100
    assert aapl["previous_close_date"] == "2026-12-29"


def test_coin_change_covers_24_hours_and_uses_one_request(api, upstream, saved_list):
    result = quotes(api, saved_list)

    bitcoin = result["BTC"]
    assert bitcoin["previous_price"] == pytest.approx(48181.95)
    assert bitcoin["change_percent"] == pytest.approx(0.9216, abs=0.001)
    assert bitcoin["latest_price_at"] == "2026-12-30T16:48:56Z"
    assert bitcoin["previous_price_at"] == "2026-12-29T16:48:56Z"
    assert bitcoin["change_basis"] == "rolling_24h"
    assert result["PEPE"]["latest_price"] == 3.83e-06

    [request] = [r for r in upstream.requests if r.url.host == "gecko.test"]
    assert request.url.params["ids"] == "bitcoin,pepe"


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.ReadTimeout("slow"), "provider_timeout"),
        (httpx.ConnectError("refused"), "provider_unreachable"),
        (httpx.Response(429), "provider_rate_limited"),
        (httpx.Response(200, html="<html>Sorry</html>"), "provider_invalid_response"),
        (httpx.Response(200, json={"chart": {"result": []}}), "provider_invalid_response"),
    ],
)
def test_yahoo_failing_keeps_every_item_and_the_coin_prices(
    api, upstream, saved_list, failure, reason
):
    upstream.on("yahoo.test/*", failure)

    result = quotes(api, saved_list)

    assert_no_prices(result["AAPL"], reason)
    assert_no_prices(result["7203.T"], reason)
    assert result["BTC"]["latest_price"] == 48626
    assert result["PEPE"]["missing"] is None


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.ConnectError("refused"), "provider_unreachable"),
        (httpx.Response(429), "provider_rate_limited"),
        (httpx.Response(503), "provider_error"),
        (httpx.Response(200, json={"status": "ok"}), "provider_invalid_response"),
        (httpx.Response(200, json=[]), "no_provider_data"),
    ],
)
def test_coingecko_failing_keeps_every_item_and_the_stock_prices(
    api, upstream, saved_list, failure, reason
):
    # History is not registered: falling back to it on these failures fails the test.
    upstream.on(MARKETS, failure)

    result = quotes(api, saved_list)

    assert_no_prices(result["BTC"], reason)
    assert_no_prices(result["PEPE"], reason)
    assert result["AAPL"]["latest_price"] == 340.09
    assert result["7203.T"]["missing"] is None


@pytest.mark.parametrize("bad", [None, 0, -1, "340.09", float("nan"), float("inf"), True, 10**400])
def test_an_invalid_price_becomes_null_and_does_not_affect_other_items(
    api, upstream, saved_list, bad
):
    chart = load("yahoo_chart_aapl_5d.json")
    chart["chart"]["result"][0]["meta"]["regularMarketPrice"] = bad
    upstream.on(AAPL, chart)
    coins = load("coingecko_markets_unknown_id_omitted.json")
    coins[0]["current_price"] = bad
    upstream.on(MARKETS, [None, *coins])

    result = quotes(api, saved_list)

    for symbol in ("AAPL", "BTC"):
        assert result[symbol]["latest_price"] is None
        assert result[symbol]["change_percent"] is None
        assert result[symbol]["missing"]["reason"] == "latest_price_missing"
    assert result["7203.T"]["missing"] is None
    assert result["PEPE"]["missing"] is None


@pytest.mark.parametrize(
    "changes",
    [
        {"price_change_24h": None},
        {"price_change_24h": 48626},  # would make the previous price zero
        {"last_updated": "0001-01-01T00:00:00Z"},
        {"last_updated": "yesterday"},
    ],
)
def test_a_coin_without_a_usable_24h_price_keeps_its_latest_price(
    api, upstream, saved_list, changes
):
    coins = copy.deepcopy(load("coingecko_markets_unknown_id_omitted.json"))
    coins[0].update(changes)
    upstream.on(MARKETS, coins)

    bitcoin = quotes(api, saved_list)["BTC"]

    assert bitcoin["latest_price"] == 48626
    assert bitcoin["previous_price"] is None
    assert bitcoin["change_percent"] is None
    assert bitcoin["missing"] is not None


def test_markets_404_falls_back_to_history_near_24_hours_ago(api, upstream, saved_list):
    latest = datetime(2026, 12, 30, 16, 30, tzinfo=UTC)

    def point(hours_ago, price):
        return [int((latest - timedelta(hours=hours_ago)).timestamp() * 1000), price]

    upstream.on(MARKETS, httpx.Response(404))
    upstream.on(
        HISTORY.format("bitcoin"),
        {"prices": [point(30, 1), point(24.6, 2), point(23.8, 100), point(20, 3), point(0, 110)]},
    )
    # The nearest point is 5 hours away from the 24-hour mark, too far to call it daily.
    upstream.on(HISTORY.format("pepe"), {"prices": [point(29, 1), point(19, 2), point(0, 4)]})

    result = quotes(api, saved_list)

    assert result["BTC"]["change_percent"] == pytest.approx(10)
    assert result["BTC"]["previous_price_at"] == "2026-12-29T16:42:00Z"
    assert result["PEPE"]["latest_price"] == 4
    assert result["PEPE"]["previous_price"] is None
    assert result["PEPE"]["missing"]["reason"] == "previous_price_missing"
