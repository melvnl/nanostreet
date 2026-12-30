from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request

from app.models.watchlists import (
    AddItemRequest,
    CreateWatchlistRequest,
    ReorderRequest,
    WatchlistDetail,
    WatchlistItem,
    WatchlistSummary,
)
from app.routers.errors import error_responses
from app.services.watchlists import WatchlistService

router = APIRouter(prefix="/watchlists", tags=["watchlists"])

Id = Annotated[int, Path(ge=1, le=2**63 - 1)]  # SQLite's largest integer


def get_service(request: Request) -> WatchlistService:
    return request.app.state.watchlists


Service = Annotated[WatchlistService, Depends(get_service)]


@router.get("")
def list_watchlists(service: Service) -> list[WatchlistSummary]:
    return service.list_all()


@router.post("", status_code=201)
def create_watchlist(body: CreateWatchlistRequest, service: Service) -> WatchlistSummary:
    return service.create(body.name)


@router.get("/{watchlist_id}", responses=error_responses(404))
async def get_watchlist(watchlist_id: Id, service: Service) -> WatchlistDetail:
    """Every saved item in saved order, with nulls and a reason where a price is missing."""
    return await service.get_detail(watchlist_id)


@router.delete("/{watchlist_id}", status_code=204, responses=error_responses(404))
def delete_watchlist(watchlist_id: Id, service: Service) -> None:
    service.delete(watchlist_id)


@router.post("/{watchlist_id}/items", status_code=201, responses=error_responses(404, 409, 503))
async def add_item(watchlist_id: Id, body: AddItemRequest, service: Service) -> WatchlistItem:
    return await service.add_item(watchlist_id, body.asset_type, body.provider_id)


@router.delete("/{watchlist_id}/items/{item_id}", status_code=204, responses=error_responses(404))
def remove_item(watchlist_id: Id, item_id: Id, service: Service) -> None:
    service.remove_item(watchlist_id, item_id)


@router.put("/{watchlist_id}/items/order", responses=error_responses(404, 409))
def reorder_items(watchlist_id: Id, body: ReorderRequest, service: Service) -> list[WatchlistItem]:
    """Send every item id of the watchlist in the new order."""
    return service.reorder(watchlist_id, body.item_ids)
