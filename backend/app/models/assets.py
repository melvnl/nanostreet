from enum import StrEnum

from pydantic import BaseModel


class AssetType(StrEnum):
    STOCK = "stock"
    CRYPTO = "crypto"


class Provider(StrEnum):
    YAHOO = "yahoo"
    COINGECKO = "coingecko"


class MissingReason(StrEnum):
    PROVIDER_TIMEOUT = "provider_timeout"
    PROVIDER_UNREACHABLE = "provider_unreachable"
    PROVIDER_RATE_LIMITED = "provider_rate_limited"
    PROVIDER_ERROR = "provider_error"
    PROVIDER_INVALID_RESPONSE = "provider_invalid_response"
    NO_PROVIDER_DATA = "no_provider_data"
    LATEST_PRICE_MISSING = "latest_price_missing"
    LATEST_PRICE_UNDATED = "latest_price_undated"
    PREVIOUS_PRICE_MISSING = "previous_price_missing"
    CURRENCY_MISSING = "currency_missing"


class Asset(BaseModel):
    """An asset is identified by asset_type and provider_id together, never by symbol."""

    asset_type: AssetType
    provider_id: str
    symbol: str
    name: str


class SearchResult(Asset):
    exchange: str | None
    market_cap_rank: int | None


class ProviderFailure(BaseModel):
    provider: Provider
    reason: MissingReason
    message: str


class SearchResponse(BaseModel):
    results: list[SearchResult]
    failures: list[ProviderFailure]
