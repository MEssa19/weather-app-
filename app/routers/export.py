from datetime import date
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import WeatherRecord, Location
from app.schemas import ExportResponse
from app.services.export_service import EXPORTERS

router = APIRouter(prefix="/export", tags=["Export"])

VALID_FORMATS = list(EXPORTERS.keys())


@router.get("/", response_model=ExportResponse)
def export_records(
    format: str = Query(..., description=f"One of: {', '.join(VALID_FORMATS)}"),
    location_id: int | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    db: Session = Depends(get_db),
):
    if format not in EXPORTERS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format '{format}'. Choose: {', '.join(VALID_FORMATS)}",
        )

    q = db.query(WeatherRecord).join(Location)
    if location_id is not None:
        q = q.filter(WeatherRecord.location_id == location_id)
    if date_from:
        q = q.filter(WeatherRecord.date_start >= date_from)
    if date_to:
        q = q.filter(WeatherRecord.date_end <= date_to)

    records = q.order_by(WeatherRecord.created_at.desc()).all()

    exporter = EXPORTERS[format]
    return exporter(records)
