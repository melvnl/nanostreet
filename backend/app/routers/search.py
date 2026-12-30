from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.models.assets import SearchResponse
from app.models.watchlists import NonBlank

router = APIRouter(tags=["search"])


@router.get("/search")
async def search_assets(q: Annotated[NonBlank, Query()], request: Request) -> SearchResponse:
    """Search both providers. A provider that failed is listed in `failures`."""
    return await request.app.state.assets.search(q)
