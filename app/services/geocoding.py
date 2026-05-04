import httpx
import logging
from app.config import get_settings
from app.utils.helpers import parse_gps

settings = get_settings()
log = logging.getLogger(__name__)


async def _get(url: str, params: dict) -> dict:
    """Shared HTTP GET with retry + exponential backoff."""
    last_exc: Exception | None = None
    for attempt in range(1, settings.MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
                r = await client.get(url, params=params)
                r.raise_for_status()
                return r.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code < 500:
                raise  # Client error — don't retry
            last_exc = exc
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            last_exc = exc

        import asyncio
        await asyncio.sleep(2 ** (attempt - 1))

    raise last_exc  # type: ignore[misc]


async def geocode(query: str, count: int = 1) -> list[dict]:
    """
    Call the Open-Meteo geocoding API.
    Returns a list of result dicts (up to `count`).
    """
    # If the query looks like GPS coords, build a synthetic result
    coords = parse_gps(query)
    if coords:
        lat, lon = coords
        return [{
            "name": f"{lat},{lon}",
            "latitude": lat,
            "longitude": lon,
            "country": None,
            "country_code": None,
            "timezone": "UTC",
            "elevation": None,
            "feature_code": "GPS",
            "admin1": None,
        }]

    try:
        data = await _get(
            settings.GEOCODING_URL,
            {"name": query, "count": count, "language": "en", "format": "json"},
        )
    except httpx.HTTPStatusError as exc:
        log.error("Geocoding API HTTP error: %s", exc)
        raise
    except Exception as exc:
        log.error("Geocoding API error: %s", exc)
        raise

    return data.get("results", [])


def normalize_location(result: dict, query_text: str) -> dict:
    """Flatten a geocoding API result into our internal location dict."""
    return {
        "query_text": query_text,
        "resolved_name": result.get("name", query_text),
        "display_name": result.get("admin1") or result.get("name"),
        "lat": result["latitude"],
        "lon": result["longitude"],
        "country_code": result.get("country_code"),
        "country": result.get("country"),
        "place_type": result.get("feature_code"),
        "timezone": result.get("timezone", "UTC"),
        "elevation": result.get("elevation"),
    }
