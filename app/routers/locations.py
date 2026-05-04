import logging
from fastapi import APIRouter, Query, HTTPException
from app.schemas import LocationSearchResponse, LocationSearchResult
from app.services.geocoding import geocode

router = APIRouter(prefix="/locations", tags=["Locations"])
log = logging.getLogger(__name__)


@router.get("/search", response_model=LocationSearchResponse)
async def search_locations(
    q: str = Query(..., min_length=3, max_length=200, description="Location search term"),
    count: int = Query(5, ge=1, le=20),
):
    try:
        results = await geocode(q, count=count)
    except Exception as exc:
        log.error("Geocoding error: %s", exc)
        raise HTTPException(status_code=503, detail="Geocoding service temporarily unavailable")

    return LocationSearchResponse(
        query=q,
        count=len(results),
        results=[
            LocationSearchResult(
                name=r.get("name", ""),
                latitude=r["latitude"],
                longitude=r["longitude"],
                country=r.get("country"),
                country_code=r.get("country_code"),
                timezone=r.get("timezone"),
                elevation=r.get("elevation"),
                feature_code=r.get("feature_code"),
                population=r.get("population"),
            )
            for r in results
        ],
    )
