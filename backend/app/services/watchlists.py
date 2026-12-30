import asyncio

from app.errors import AppError
from app.models.assets import AssetType, MissingReason
from app.models.errors import ErrorCode
from app.models.watchlists import (
    ChangeBasis,
    Quote,
    QuotedItem,
    WatchlistDetail,
    WatchlistItem,
    WatchlistSummary,
)
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.upstream import UpstreamError
from app.repositories.watchlists import WatchlistRepository
from app.repositories.yahoo import YahooRepository
from app.services.assets import AssetService
from app.services.daily_change import (
    coin_quote,
    coin_quote_from_history,
    empty_quote,
    stock_quote,
)


class WatchlistService:
    def __init__(
        self,
        watchlists: WatchlistRepository,
        assets: AssetService,
        yahoo: YahooRepository,
        coingecko: CoinGeckoRepository,
    ):
        self.watchlists = watchlists
        self.assets = assets
        self.yahoo = yahoo
        self.coingecko = coingecko

    def create(self, name: str) -> WatchlistSummary:
        return self.watchlists.create(name)

    def list_all(self) -> list[WatchlistSummary]:
        return self.watchlists.list_all()

    def delete(self, watchlist_id: int) -> None:
        self.watchlists.delete(watchlist_id)

    async def add_item(
        self, watchlist_id: int, asset_type: AssetType, provider_id: str
    ) -> WatchlistItem:
        self.watchlists.get(watchlist_id)
        try:
            if asset_type == AssetType.STOCK:
                asset = await self.assets.find_stock(provider_id)
            else:
                asset = await self.assets.find_coin(provider_id)
        except UpstreamError as error:
            raise AppError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                f"Could not check {provider_id}: {error.message} Try again later.",
            ) from error
        if asset is None:
            raise AppError(ErrorCode.UNKNOWN_ASSET, f"There is no {asset_type} {provider_id}.")
        return self.watchlists.add_item(watchlist_id, asset)

    def remove_item(self, watchlist_id: int, item_id: int) -> None:
        self.watchlists.get(watchlist_id)
        self.watchlists.remove_item(watchlist_id, item_id)

    def reorder(self, watchlist_id: int, item_ids: list[int]) -> list[WatchlistItem]:
        self.watchlists.get(watchlist_id)
        self.watchlists.reorder(watchlist_id, item_ids)
        return self.watchlists.list_items(watchlist_id)

    async def get_detail(self, watchlist_id: int) -> WatchlistDetail:
        watchlist = self.watchlists.get(watchlist_id)
        items = self.watchlists.list_items(watchlist_id)
        symbols = [i.provider_id for i in items if i.asset_type == AssetType.STOCK]
        coin_ids = [i.provider_id for i in items if i.asset_type == AssetType.CRYPTO]

        stocks, coins = await asyncio.gather(
            asyncio.gather(*(self.quote_stock(symbol) for symbol in symbols)),
            self.quote_coins(coin_ids),
        )
        quotes = {
            AssetType.STOCK: dict(zip(symbols, stocks, strict=True)),
            AssetType.CRYPTO: coins,
        }
        return WatchlistDetail(
            id=watchlist.id,
            name=watchlist.name,
            items=[
                QuotedItem(**item.model_dump(), quote=quotes[item.asset_type][item.provider_id])
                for item in items
            ],
        )

    async def quote_stock(self, symbol: str) -> Quote:
        try:
            chart = await self.yahoo.get_chart(symbol)
        except UpstreamError as error:
            return empty_quote(ChangeBasis.PREVIOUS_CLOSE, error.reason, error.message)
        if chart is None:
            return empty_quote(
                ChangeBasis.PREVIOUS_CLOSE,
                MissingReason.NO_PROVIDER_DATA,
                "Yahoo Finance has no data for this stock.",
            )
        return stock_quote(chart)

    async def quote_coins(self, coin_ids: list[str]) -> dict[str, Quote]:
        if not coin_ids:
            return {}
        try:
            rows = await self.coingecko.get_markets(coin_ids)
        except UpstreamError as error:
            if error.status_code == 404:
                quotes = await asyncio.gather(*(self.quote_from_history(id) for id in coin_ids))
                return dict(zip(coin_ids, quotes, strict=True))
            failed = empty_quote(ChangeBasis.ROLLING_24H, error.reason, error.message)
            return dict.fromkeys(coin_ids, failed)
        return {id: coin_quote(rows[id]) if id in rows else unknown_coin() for id in coin_ids}

    async def quote_from_history(self, coin_id: str) -> Quote:
        try:
            return coin_quote_from_history(await self.coingecko.get_price_history(coin_id))
        except UpstreamError as error:
            if error.status_code == 404:
                return unknown_coin()
            return empty_quote(ChangeBasis.ROLLING_24H, error.reason, error.message)


def unknown_coin() -> Quote:
    return empty_quote(
        ChangeBasis.ROLLING_24H,
        MissingReason.NO_PROVIDER_DATA,
        "CoinGecko has no data for this coin.",
    )
