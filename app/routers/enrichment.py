import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Location, EnrichmentData
from app.schemas import YouTubeResponse, MapResponse, AirQualityResponse
from app.services.youtube_api import fetch_youtube_videos
from app.services.map_service import build_map_data
from app.utils.exceptions import RecordNotFoundError, ServiceUnavailableError, ExternalAPIError
from app.config import get_settings

import httpx

router = APIRouter(prefix="/enrichment", tags=["Enrichment"])
log = logging.getLogger(__name__)
settings = get_settings()


def _get_location(location_id: int, db: Session) -> Location:
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise RecordNotFoundError(location_id)
    return loc


def _get_or_create_cache(location_id: int, record_type: str, db: Session) -> EnrichmentData | None:
    return (
        db.query(EnrichmentData)
        .filter(
            EnrichmentData.location_id == location_id,
            EnrichmentData.record_type == record_type,
        )
        .first()
    )


def _upsert_cache(location_id: int, record_type: str, data: dict, db: Session):
    existing = _get_or_create_cache(location_id, record_type, db)
    if existing:
        existing.data = data
        existing.fetched_at = datetime.utcnow()
    else:
        db.add(EnrichmentData(location_id=location_id, record_type=record_type, data=data))
    db.commit()


# ─── YouTube ─────────────────────────────────────────────────────────────────

@router.get("/{location_id}/youtube", response_model=YouTubeResponse)
async def get_youtube_videos(
    location_id: int,
    max_results: int = Query(3, ge=1, le=10),
    db: Session = Depends(get_db),
):
    if not settings.YOUTUBE_API_KEY:
        raise ServiceUnavailableError("YouTube API")

    loc = _get_location(location_id, db)

    try:
        videos = await fetch_youtube_videos(loc.resolved_name, max_results=max_results)
    except ValueError:
        raise ServiceUnavailableError("YouTube API")
    except Exception as exc:
        log.error("YouTube fetch error: %s", exc)
        raise ExternalAPIError("YouTube API error")

    data = {"videos": videos}
    _upsert_cache(location_id, "youtube", data, db)

    return YouTubeResponse(
        location_id=location_id,
        videos=[v for v in videos],
        fetched_at=datetime.utcnow(),
    )


# ─── Map ─────────────────────────────────────────────────────────────────────

@router.get("/{location_id}/map", response_model=MapResponse)
def get_map(location_id: int, db: Session = Depends(get_db)):
    loc = _get_location(location_id, db)
    data = build_map_data(loc.lat, loc.lon)
    _upsert_cache(location_id, "map", data, db)

    return MapResponse(
        location_id=location_id,
        data={
            "embed_url": data["embed_url"],
            "openstreetmap_url": data["openstreetmap_url"],
            "google_maps_url": data["google_maps_url"],
            "coordinates": data["coordinates"],
            "zoom_recommended": data["zoom_recommended"],
        },
        fetched_at=datetime.utcnow(),
    )


# ─── Air Quality ─────────────────────────────────────────────────────────────

@router.get("/{location_id}/air-quality", response_model=AirQualityResponse)
async def get_air_quality(location_id: int, db: Session = Depends(get_db)):
    loc = _get_location(location_id, db)

    params = {
        "latitude": loc.lat,
        "longitude": loc.lon,
        "current": "pm2_5,pm10,ozone,uv_index,nitrogen_dioxide,sulphur_dioxide",
        "timezone": loc.timezone or "UTC",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            r = await client.get(settings.AIR_QUALITY_URL, params=params)
            r.raise_for_status()
            raw = r.json()
    except Exception as exc:
        log.error("Air quality API error: %s", exc)
        raise ExternalAPIError("Air quality service temporarily unavailable")

    current = raw.get("current", {})
    _upsert_cache(location_id, "aqi", current, db)

    return AirQualityResponse(
        location_id=location_id,
        data=current,
        fetched_at=datetime.utcnow(),
    )
