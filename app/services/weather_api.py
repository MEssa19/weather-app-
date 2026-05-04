import httpx
import logging
from datetime import date, timedelta
from app.config import get_settings
from app.utils.helpers import wmo_description, today

settings = get_settings()
log = logging.getLogger(__name__)

CURRENT_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "weather_code",
    "wind_speed_10m",
    "wind_direction_10m",
    "surface_pressure",
    "visibility",
    "precipitation",
]

DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "uv_index_max",
    "precipitation_sum",
    "weather_code",
    "sunrise",
    "sunset",
]


async def fetch_weather(
    lat: float,
    lon: float,
    date_start: date,
    date_end: date,
    timezone: str = "UTC",
) -> dict:
    """
    Fetch weather data from Open-Meteo.
    Chooses forecast vs archive endpoint automatically.
    Returns a normalized weather dict ready for DB insertion.
    """
    archive_cutoff = today() - timedelta(days=5)
    use_archive = date_end <= archive_cutoff
    endpoint = settings.ARCHIVE_URL if use_archive else settings.FORECAST_URL

    params: dict = {
        "latitude": lat,
        "longitude": lon,
        "timezone": timezone,
        "start_date": date_start.isoformat(),
        "end_date": date_end.isoformat(),
        "daily": ",".join(DAILY_VARS),
    }

    if not use_archive:
        params["current"] = ",".join(CURRENT_VARS)

    try:
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            r = await client.get(endpoint, params=params)
            r.raise_for_status()
            raw = r.json()
    except httpx.HTTPStatusError as exc:
        log.error("Weather API HTTP error %s", exc.response.status_code)
        raise
    except Exception as exc:
        log.error("Weather API error: %s", exc)
        raise

    current = raw.get("current", {})
    daily = raw.get("daily", {})

    # Pull first day's daily values as representative
    def first(key: str):
        vals = daily.get(key)
        return vals[0] if vals else None

    weather_code = (
        current.get("weather_code")
        if current
        else first("weather_code")
    )

    return {
        "temperature": current.get("temperature_2m") if current else first("temperature_2m_max"),
        "feels_like": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "wind_speed": current.get("wind_speed_10m"),
        "wind_direction": current.get("wind_direction_10m"),
        "weather_code": weather_code,
        "weather_desc": wmo_description(weather_code),
        "pressure": current.get("surface_pressure"),
        "visibility": current.get("visibility"),
        "uv_index": first("uv_index_max"),
        "precipitation": current.get("precipitation"),
        "daily_data": daily,
        "raw_response": raw,
        "api_source": "open-meteo",
    }
