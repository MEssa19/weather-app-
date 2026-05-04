import re
from datetime import date

# WMO Weather Interpretation Code → Human-readable description
WMO_CODE_MAP: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Heavy freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

GPS_PATTERN = re.compile(
    r"^(?P<lat>-?\d+(?:\.\d+)?)\s*,\s*(?P<lon>-?\d+(?:\.\d+)?)$"
)


def parse_gps(query: str) -> tuple[float, float] | None:
    """Return (lat, lon) if query looks like GPS coordinates, else None."""
    m = GPS_PATTERN.match(query.strip())
    if not m:
        return None
    lat, lon = float(m.group("lat")), float(m.group("lon"))
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return lat, lon
    return None


def wmo_description(code: int | None) -> str:
    if code is None:
        return "Unknown"
    return WMO_CODE_MAP.get(code, f"Code {code}")


def today() -> date:
    return date.today()


def escape_csv(value) -> str:
    if value is None:
        return ""
    s = str(value)
    if any(c in s for c in (",", '"', "\n")):
        return '"' + s.replace('"', '""') + '"'
    return s


def escape_xml(value) -> str:
    if value is None:
        return ""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
