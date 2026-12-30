import sqlite3

import httpx
import pytest
from conftest import load, make_chart
from fastapi.testclient import TestClient

from app.main import create_app

CHART = "yahoo.test/v8/finance/chart"
MARKETS = "gecko.test/api/v3/coins/markets"


def item_ids(api, watchlist_id):
    return [item["id"] for item in api.get(f"/watchlists/{watchlist_id}").json()["items"]]


def test_deleting_a_watchlist_removes_it_and_leaves_others_alone(api, saved_list, tmp_path):
    other = api.post("/watchlists", json={"name": "  Other  "}).json()
    assert other["name"] == "Other"
    assert api.post("/watchlists", json={"name": "   "}).status_code == 422
    assert [(w["name"], w["item_count"]) for w in api.get("/watchlists").json()] == [
        ("Mixed", 4),
        ("Other", 0),
    ]

    assert api.delete(f"/watchlists/{saved_list}").status_code == 204

    assert [w["name"] for w in api.get("/watchlists").json()] == ["Other"]
    assert api.get(f"/watchlists/{saved_list}").status_code == 404
    assert api.delete(f"/watchlists/{saved_list}").status_code == 404
    # Leftover items would be invisible through the API.
    connection = sqlite3.connect(tmp_path / "test.db")
    assert connection.execute("SELECT COUNT(*) FROM items").fetchone() == (0,)
    connection.close()


def test_both_spellings_of_brk_b_are_one_asset_but_eth_stock_and_coin_are_two(api, upstream):
    upstream.on(f"{CHART}/BRK-B", make_chart("BRK-B", name="Berkshire Hathaway Inc."))
    upstream.on(f"{CHART}/ETH", make_chart("ETH", instrument_type="ETF"))
    upstream.on(MARKETS, [{"id": "ETH", "symbol": "eth", "name": "Coin with the same id"}])
    url = f"/watchlists/{api.post('/watchlists', json={'name': 'A'}).json()['id']}/items"

    added = api.post(url, json={"asset_type": "stock", "provider_id": "BRK.B"})
    again = api.post(url, json={"asset_type": "stock", "provider_id": "BRK-B"})
    stock = api.post(url, json={"asset_type": "stock", "provider_id": "ETH"})
    coin = api.post(url, json={"asset_type": "crypto", "provider_id": "ETH"})

    assert added.status_code == 201
    assert (added.json()["provider_id"], added.json()["symbol"]) == ("BRK-B", "BRK.B")
    assert (again.status_code, again.json()["code"]) == (409, "duplicate_asset")
    assert (stock.status_code, coin.status_code) == (201, 201)


@pytest.mark.parametrize("symbol", ["SHEL.L", "7203.T"])
def test_exchange_suffixes_are_not_treated_as_share_classes(api, upstream, symbol):
    upstream.on(f"{CHART}/{symbol}", make_chart(symbol))
    watchlist_id = api.post("/watchlists", json={"name": "A"}).json()["id"]

    item = api.post(
        f"/watchlists/{watchlist_id}/items", json={"asset_type": "stock", "provider_id": symbol}
    ).json()

    assert (item["provider_id"], item["symbol"]) == (symbol, symbol)


def test_an_outage_is_never_reported_as_an_unknown_asset(api, upstream):
    watchlist_id = api.post("/watchlists", json={"name": "A"}).json()["id"]

    def add(asset_type, provider_id):
        response = api.post(
            f"/watchlists/{watchlist_id}/items",
            json={"asset_type": asset_type, "provider_id": provider_id},
        )
        return response.status_code, response.json()["code"]

    # CoinGecko answers 200 and just leaves the unknown id out.
    upstream.on(MARKETS, load("coingecko_markets_unknown_id_omitted.json"))
    upstream.on(f"{CHART}/NOPE", httpx.Response(404))
    upstream.on(f"{CHART}/BTC-USD", make_chart("BTC-USD", instrument_type="CRYPTOCURRENCY"))
    assert add("crypto", "nosuchcoinzzz") == (404, "unknown_asset")
    assert add("stock", "NOPE") == (404, "unknown_asset")
    assert add("stock", "BTC-USD") == (404, "unknown_asset")

    # Without /coins/markets, the search endpoint can still confirm a coin.
    upstream.on(MARKETS, httpx.Response(404))
    upstream.on("gecko.test/api/v3/search", load("coingecko_search_pepe.json"))
    assert add("crypto", "pepe-nope") == (404, "unknown_asset")
    watchlist_url = f"/watchlists/{watchlist_id}/items"
    pepe = api.post(watchlist_url, json={"asset_type": "crypto", "provider_id": "pepe"}).json()
    assert (pepe["symbol"], pepe["name"]) == ("PEPE", "Pepe")
    assert api.delete(f"{watchlist_url}/{pepe['id']}").status_code == 204

    upstream.on("gecko.test/*", httpx.Response(429))
    upstream.on("yahoo.test/*", httpx.Response(200, html="<html>Try later</html>"))
    assert add("crypto", "bitcoin") == (503, "provider_unavailable")
    assert add("stock", "AAPL") == (503, "provider_unavailable")
    upstream.on("yahoo.test/*", httpx.Response(500))
    assert add("stock", "AAPL") == (503, "provider_unavailable")
    # Yahoo can also say "Not Found" in the body of a 200.
    upstream.on("yahoo.test/*", {"chart": {"result": None, "error": {"code": "Not Found"}}})
    assert add("stock", "NOPE") == (404, "unknown_asset")
    assert item_ids(api, watchlist_id) == []


def test_reorder_saves_the_order_and_rejects_anything_but_a_permutation(api, saved_list):
    a, b, c, d = item_ids(api, saved_list)
    url = f"/watchlists/{saved_list}/items/order"

    assert api.put(url, json={"item_ids": [d, b, a, c]}).status_code == 200
    assert item_ids(api, saved_list) == [d, b, a, c]

    for bad in ([a, b, c], [a, b, c, d, 999], [a, b, c, c], []):
        response = api.put(url, json={"item_ids": bad})
        assert (response.status_code, response.json()["code"]) == (409, "order_mismatch")
    assert item_ids(api, saved_list) == [d, b, a, c]


@pytest.mark.parametrize("other_phone", ["adds an item", "removes an item"])
def test_two_phones_an_out_of_date_reorder_changes_nothing(api, upstream, saved_list, other_phone):
    items_url = f"/watchlists/{saved_list}/items"
    seen_by_first_phone = item_ids(api, saved_list)

    if other_phone == "adds an item":
        upstream.on(f"{CHART}/MSFT", make_chart("MSFT"))
        msft = {"asset_type": "stock", "provider_id": "MSFT"}
        assert api.post(items_url, json=msft).status_code == 201
    else:
        assert api.delete(f"{items_url}/{seen_by_first_phone[0]}").status_code == 204
    current = item_ids(api, saved_list)
    assert current != seen_by_first_phone

    out_of_date = list(reversed(seen_by_first_phone))
    response = api.put(f"{items_url}/order", json={"item_ids": out_of_date})

    assert (response.status_code, response.json()["code"]) == (409, "order_mismatch")
    assert item_ids(api, saved_list) == current


def test_a_removed_item_stays_removed_and_new_items_go_last(api, saved_list):
    a, b, c, d = item_ids(api, saved_list)
    items_url = f"/watchlists/{saved_list}/items"

    assert api.delete(f"{items_url}/{d}").status_code == 204
    assert api.delete(f"{items_url}/{d}").status_code == 404
    readded = api.post(items_url, json={"asset_type": "crypto", "provider_id": "pepe"}).json()

    # A reused id would let an out-of-date reorder pass as a valid one.
    assert readded["id"] != d
    assert item_ids(api, saved_list) == [a, b, c, readded["id"]]
    assert api.put(f"{items_url}/order", json={"item_ids": [d, a, b, c]}).status_code == 409


def test_watchlists_do_not_affect_each_other(api, saved_list):
    other = api.post("/watchlists", json={"name": "Other"}).json()["id"]
    aapl = {"asset_type": "stock", "provider_id": "AAPL"}
    assert api.post(f"/watchlists/{other}/items", json=aapl).status_code == 201

    [first, *_] = before = item_ids(api, saved_list)
    assert api.delete(f"/watchlists/{other}/items/{first}").status_code == 404
    assert item_ids(api, saved_list) == before


def test_items_and_their_order_survive_a_restart(api, upstream, saved_list):
    new_order = list(reversed(item_ids(api, saved_list)))
    api.put(f"/watchlists/{saved_list}/items/order", json={"item_ids": new_order})

    with TestClient(create_app(httpx.MockTransport(upstream.handle))) as restarted:
        assert item_ids(restarted, saved_list) == new_order
