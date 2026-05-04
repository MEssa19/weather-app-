from datetime import datetime


def build_map_data(lat: float, lon: float, zoom: int = 12) -> dict:
    """
    Generate map URLs and embed data for a given coordinate pair.
    Uses OpenStreetMap (no API key required).
    """
    bbox_delta = 0.05
    bbox = f"{lon - bbox_delta},{lat - bbox_delta},{lon + bbox_delta},{lat + bbox_delta}"

    embed_url = (
        f"https://www.openstreetmap.org/export/embed.html"
        f"?bbox={bbox}&layer=mapnik&marker={lat},{lon}"
    )
    osm_url = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}&zoom={zoom}"
    gmaps_url = f"https://www.google.com/maps?q={lat},{lon}"

    return {
        "embed_url": embed_url,
        "openstreetmap_url": osm_url,
        "google_maps_url": gmaps_url,
        "coordinates": {"lat": lat, "lon": lon},
        "zoom_recommended": zoom,
        "fetched_at": datetime.utcnow().isoformat(),
    }
