from datetime import date, timedelta
from app.utils.helpers import today, parse_gps
from app.config import get_settings

settings = get_settings()


def validate_date_range(date_start: date, date_end: date) -> list[dict]:
    errors = []
    min_hist = date(settings.MIN_HISTORICAL_YEAR, 1, 1)
    max_future = today() + timedelta(days=settings.MAX_FORECAST_DAYS)

    if date_end < date_start:
        errors.append({
            "field": "date_end",
            "message": "End date must be after or equal to start date",
        })

    if date_start < min_hist:
        errors.append({
            "field": "date_start",
            "message": f"Historical data only available from {min_hist} onwards",
        })

    duration = (date_end - date_start).days
    if duration > settings.MAX_DATE_RANGE_DAYS:
        errors.append({
            "field": "date_range",
            "message": f"Date range cannot exceed {settings.MAX_DATE_RANGE_DAYS} days",
        })

    return errors


def validate_location_query(query: str) -> tuple[bool, list[dict], str]:
    """Returns (is_valid, errors, sanitized_query)."""
    errors = []

    if not query or not query.strip():
        return False, [{"field": "location_query", "message": "Location query is required"}], ""

    q = query.strip()

    if len(q) < 2:
        errors.append({"field": "location_query", "message": "At least 2 characters required"})

    if len(q) > 500:
        errors.append({"field": "location_query", "message": "Cannot exceed 500 characters"})

    # Basic XSS sanitization
    sanitized = q.replace("<", "").replace(">", "").replace('"', "").replace("'", "")

    # If GPS-shaped, validate coordinate bounds
    coords = parse_gps(sanitized)
    if parse_gps(sanitized) is None and "," in sanitized:
        # Looks like it was meant to be GPS but failed bounds check
        errors.append({
            "field": "location_query",
            "message": "GPS coordinates out of bounds. Lat: -90 to 90, Lon: -180 to 180",
        })

    return len(errors) == 0, errors, sanitized
