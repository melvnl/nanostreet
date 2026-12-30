from enum import StrEnum

from pydantic import BaseModel


class ErrorCode(StrEnum):
    WATCHLIST_NOT_FOUND = "watchlist_not_found"
    ITEM_NOT_FOUND = "item_not_found"
    UNKNOWN_ASSET = "unknown_asset"
    DUPLICATE_ASSET = "duplicate_asset"
    ORDER_MISMATCH = "order_mismatch"
    PROVIDER_UNAVAILABLE = "provider_unavailable"


class ErrorResponse(BaseModel):
    code: ErrorCode
    message: str
