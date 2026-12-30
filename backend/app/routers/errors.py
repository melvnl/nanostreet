from fastapi import Request
from fastapi.responses import JSONResponse

from app.errors import AppError
from app.models.errors import ErrorCode, ErrorResponse

STATUS_CODES = {
    ErrorCode.WATCHLIST_NOT_FOUND: 404,
    ErrorCode.ITEM_NOT_FOUND: 404,
    ErrorCode.UNKNOWN_ASSET: 404,
    ErrorCode.DUPLICATE_ASSET: 409,
    ErrorCode.ORDER_MISMATCH: 409,
    ErrorCode.PROVIDER_UNAVAILABLE: 503,
}


def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    body = ErrorResponse(code=error.code, message=error.message)
    return JSONResponse(body.model_dump(), status_code=STATUS_CODES[error.code])


def error_responses(*status_codes: int) -> dict:
    """Documents these error statuses in the OpenAPI schema."""
    return {status_code: {"model": ErrorResponse} for status_code in status_codes}
