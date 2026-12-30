import asyncio
import re

from app.models.assets import (
    AssetType,
    ProviderFailure,
    SearchResponse,
    SearchResult,
)
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.upstream import UpstreamError
from app.repositories.yahoo import YahooRepository
from app.services.daily_change import text

STOCK_KINDS = ("EQUITY", "ETF")
YAHOO_SYMBOL = re.compile(r"[A-Z0-9][A-Z0-9.&-]{0,19}")


def to_yahoo_symbol(symbol: str) -> str:
    """BRK.B -> BRK-B. Only A and B are share classes: .L, .T, .F and .V are exchanges."""
    return re.sub(r"^([A-Z]{1,5})\.([AB])$", r"\1-\2", symbol.strip().upper())


def to_display_symbol(yahoo_symbol: str) -> str:
    return re.sub(r"^([A-Z]{1,5})-([AB])$", r"\1.\2", yahoo_symbol)


class AssetService:
    def __init__(self, yahoo: YahooRepository, coingecko: CoinGeckoRepository):
        self.yahoo = yahoo
        self.coingecko = coingecko

    async def search(self, query: str) -> SearchResponse:
        # Yahoo's search leaves out some exact matches (ETH, BRK.B), so look those up directly.
        answers = await asyncio.gather(
            self.find_stock(query),
            self.search_stocks(query),
            self.search_coins(query),
            return_exceptions=True,
        )
        results, failures = {}, {}
        for answer in answers:
            if isinstance(answer, UpstreamError):
                failures[answer.provider] = ProviderFailure(
                    provider=answer.provider, reason=answer.reason, message=answer.message
                )
            elif isinstance(answer, BaseException):
                raise answer
            elif answer is not None:
                found = answer if isinstance(answer, list) else [answer]
                for result in found:
                    results.setdefault((result.asset_type, result.provider_id), result)

        # Exact symbol matches first; sorting keeps the providers' order otherwise.
        symbol = to_display_symbol(to_yahoo_symbol(query))
        return SearchResponse(
            results=sorted(results.values(), key=lambda result: result.symbol != symbol),
            failures=list(failures.values()),
        )

    async def search_stocks(self, query: str) -> list[SearchResult]:
        return [
            stock_result(
                row["symbol"],
                name=text(row.get("longname")) or text(row.get("shortname")),
                exchange=text(row.get("exchDisp")) or text(row.get("exchange")),
            )
            for row in await self.yahoo.search(query)
            if row.get("quoteType") in STOCK_KINDS and text(row.get("symbol"))
        ]

    async def search_coins(self, query: str) -> list[SearchResult]:
        return [coin_result(row) for row in await self.coingecko.search(query) if is_coin(row)]

    async def find_stock(self, symbol: str) -> SearchResult | None:
        """The stock with exactly this symbol, or None if there is no such stock."""
        yahoo_symbol = to_yahoo_symbol(symbol)
        if not YAHOO_SYMBOL.fullmatch(yahoo_symbol):
            return None
        chart = await self.yahoo.get_chart(yahoo_symbol)
        if chart is None or chart["meta"].get("instrumentType") not in (*STOCK_KINDS, None):
            return None
        meta = chart["meta"]
        return stock_result(
            yahoo_symbol,
            name=text(meta.get("longName")) or text(meta.get("shortName")),
            exchange=text(meta.get("fullExchangeName")) or text(meta.get("exchangeName")),
        )

    async def find_coin(self, coin_id: str) -> SearchResult | None:
        """The coin with exactly this id, or None if there is no such coin."""
        try:
            row = (await self.coingecko.get_markets([coin_id])).get(coin_id)
        except UpstreamError as error:
            if error.status_code != 404:
                raise
            # /coins/markets itself is unavailable. Search also returns ids and names.
            coins = await self.coingecko.search(coin_id)
            row = next((coin for coin in coins if coin.get("id") == coin_id), None)
        return coin_result(row) if row else None


def stock_result(yahoo_symbol: str, name: str | None, exchange: str | None) -> SearchResult:
    symbol = to_display_symbol(yahoo_symbol)
    return SearchResult(
        asset_type=AssetType.STOCK,
        provider_id=yahoo_symbol,
        symbol=symbol,
        name=name or symbol,
        exchange=exchange,
        market_cap_rank=None,
    )


def is_coin(row: dict) -> bool:
    return text(row.get("id")) is not None


def coin_result(row: dict) -> SearchResult:
    rank = row.get("market_cap_rank")
    return SearchResult(
        asset_type=AssetType.CRYPTO,
        provider_id=row["id"],
        symbol=(text(row.get("symbol")) or row["id"]).upper(),
        name=text(row.get("name")) or row["id"],
        exchange=None,
        market_cap_rank=rank if isinstance(rank, int) else None,
    )
