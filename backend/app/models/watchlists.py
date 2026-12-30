from datetime import date, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.models.assets import Asset, AssetType, MissingReason

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CreateWatchlistRequest(BaseModel):
    name: NonBlank


class AddItemRequest(BaseModel):
    asset_type: AssetType
    provider_id: NonBlank


class ReorderRequest(BaseModel):
    item_ids: list[int]


class Watchlist(BaseModel):
    id: int
    name: str


class WatchlistSummary(Watchlist):
    item_count: int


class WatchlistItem(Asset):
    id: int


class ChangeBasis(StrEnum):
    PREVIOUS_CLOSE = "previous_close"
    ROLLING_24H = "rolling_24h"


class MissingData(BaseModel):
    reason: MissingReason
    message: str


class Quote(BaseModel):
    """Prices of one asset. Anything missing is null, and `missing` says why.

    A stock's previous price is a closing price, so it has a trading date
    (`previous_close_date`). A coin's is the price at an instant (`previous_price_at`).
    """

    currency: str | None
    latest_price: float | None
    latest_price_at: datetime | None
    previous_price: float | None
    previous_price_at: datetime | None
    previous_close_date: date | None
    change_percent: float | None
    change_basis: ChangeBasis
    missing: MissingData | None


class QuotedItem(WatchlistItem):
    quote: Quote


class WatchlistDetail(Watchlist):
    items: list[QuotedItem]
