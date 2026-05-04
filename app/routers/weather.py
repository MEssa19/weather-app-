import logging
from datetime import date
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.database import get_db
from app.models import Location, WeatherRecord
from app.schemas import (
    WeatherRecordCreate,
    WeatherRecordUpdate,
    WeatherRecordResponse,
    WeatherRecordListResponse,
    DeleteResponse,
)
from app.services.geocoding import geocode, normalize_location
from app.services.weather_api import fetch_weather
from app.utils.exceptions import (
    LocationNotFoundError,
    RecordNotFoundError,
    ExternalAPIError,
)
from app.utils.validators import validate_date_range

router = APIRouter(prefix="/weather", tags=["Weather Records"])
log = logging.getLogger(__name__)


# ─── Helpers ─────────────────────────────────────────────────────────────────

async def _resolve_or_create_location(query: str, db: Session) -> Location:
    """Geocode query, find/create Location row, return the ORM object."""
    try:
        results = await geocode(query)
    except Exception as exc:
        log.error("Geocoding failed: %s", exc)
        raise ExternalAPIError("Geocoding service temporarily unavailable", 503)

    if not results:
        raise LocationNotFoundError(query)

    loc_data = normalize_location(results[0], query)
    lat, lon, place_type = loc_data["lat"], loc_data["lon"], loc_data["place_type"]

    existing = (
        db.query(Location)
        .filter(
            Location.lat == lat,
            Location.lon == lon,
            Location.place_type == place_type,
        )
        .first()
    )
    if existing:
        return existing

    location = Location(**loc_data)
    db.add(location)
    db.flush()
    return location


async def _fetch_and_apply_weather(record: WeatherRecord, location: Location, db: Session):
    """Call weather API and write all metrics onto `record`."""
    try:
        w = await fetch_weather(
            location.lat,
            location.lon,
            record.date_start,
            record.date_end,
            timezone=location.timezone or "UTC",
        )
    except Exception as exc:
        log.error("Weather API failed: %s", exc)
        raise ExternalAPIError("Weather service temporarily unavailable")

    for field, value in w.items():
        setattr(record, field, value)


# ─── POST /weather ────────────────────────────────────────────────────────────

@router.post("/", response_model=WeatherRecordResponse, status_code=201)
async def create_weather_record(payload: WeatherRecordCreate, db: Session = Depends(get_db)):
    # Validate dates
    date_errors = validate_date_range(payload.date_start, payload.date_end)
    if date_errors:
        raise HTTPException(status_code=422, detail=date_errors)

    location = await _resolve_or_create_location(payload.location_query, db)

    record = WeatherRecord(
        location=location,
        user_query=payload.location_query,
        date_start=payload.date_start,
        date_end=payload.date_end,
        notes=payload.notes,
    )
    db.add(record)
    await _fetch_and_apply_weather(record, location, db)
    db.commit()
    db.refresh(record)
    return record


# ─── GET /weather ─────────────────────────────────────────────────────────────

@router.get("/", response_model=WeatherRecordListResponse)
def list_weather_records(
    location_id: int | None = Query(None),
    location_query: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(WeatherRecord).join(Location)

    if location_id is not None:
        q = q.filter(WeatherRecord.location_id == location_id)
    if location_query:
        pattern = f"%{location_query}%"
        q = q.filter(
            or_(
                WeatherRecord.user_query.ilike(pattern),
                Location.resolved_name.ilike(pattern),
            )
        )
    if date_from:
        q = q.filter(WeatherRecord.date_start >= date_from)
    if date_to:
        q = q.filter(WeatherRecord.date_end <= date_to)

    total = q.count()
    records = (
        q.order_by(WeatherRecord.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"total": total, "page": page, "page_size": page_size, "records": records}


# ─── GET /weather/{id} ───────────────────────────────────────────────────────

@router.get("/{record_id}", response_model=WeatherRecordResponse)
def get_weather_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not record:
        raise RecordNotFoundError(record_id)
    return record


# ─── PUT /weather/{id} ───────────────────────────────────────────────────────

@router.put("/{record_id}", response_model=WeatherRecordResponse)
async def update_weather_record(
    record_id: int,
    payload: WeatherRecordUpdate,
    db: Session = Depends(get_db),
):
    record = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not record:
        raise RecordNotFoundError(record_id)

    # Resolve new dates (fall back to existing)
    new_start = payload.date_start or record.date_start
    new_end = payload.date_end or record.date_end
    date_errors = validate_date_range(new_start, new_end)
    if date_errors:
        raise HTTPException(status_code=422, detail=date_errors)

    need_weather_refetch = False

    if payload.location_query:
        location = await _resolve_or_create_location(payload.location_query, db)
        record.location = location
        record.user_query = payload.location_query
        need_weather_refetch = True

    if payload.date_start or payload.date_end:
        record.date_start = new_start
        record.date_end = new_end
        need_weather_refetch = True

    if payload.notes is not None:
        record.notes = payload.notes

    if payload.user_query and not payload.location_query:
        record.user_query = payload.user_query

    if need_weather_refetch:
        await _fetch_and_apply_weather(record, record.location, db)

    db.commit()
    db.refresh(record)
    return record


# ─── DELETE /weather/{id} ────────────────────────────────────────────────────

@router.delete("/{record_id}", response_model=DeleteResponse)
def delete_weather_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not record:
        raise RecordNotFoundError(record_id)

    location_id = record.location_id
    db.delete(record)
    db.flush()

    remaining = (
        db.query(func.count(WeatherRecord.id))
        .filter(WeatherRecord.location_id == location_id)
        .scalar()
    )
    location_cleaned = remaining == 0
    if location_cleaned:
        db.query(Location).filter(Location.id == location_id).delete()

    db.commit()
    return {
        "message": f"Weather record {record_id} deleted successfully",
        "deleted_id": record_id,
        "location_cleaned": location_cleaned,
    }
