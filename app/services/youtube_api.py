import httpx
import logging
from datetime import datetime
from app.config import get_settings

settings = get_settings()
log = logging.getLogger(__name__)


async def fetch_youtube_videos(location_name: str, max_results: int = 3) -> list[dict]:
    """
    Fetch YouTube videos for a location using YouTube Data API v3.
    Returns a list of video dicts.
    Raises ServiceUnavailableError if YOUTUBE_API_KEY is not set.
    """
    if not settings.YOUTUBE_API_KEY:
        raise ValueError("YOUTUBE_API_KEY is not configured")

    query = f"{location_name} travel guide weather"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": min(max_results, 10),
        "key": settings.YOUTUBE_API_KEY,
    }

    try:
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            r = await client.get(settings.YOUTUBE_API_URL, params=params)
            r.raise_for_status()
            data = r.json()
    except Exception as exc:
        log.error("YouTube API error: %s", exc)
        raise

    videos = []
    for item in data.get("items", []):
        vid_id = item["id"]["videoId"]
        snippet = item["snippet"]
        videos.append({
            "title": snippet.get("title", ""),
            "description": snippet.get("description", ""),
            "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
            "channel": snippet.get("channelTitle", ""),
            "video_id": vid_id,
            "embed_url": f"https://www.youtube.com/embed/{vid_id}",
            "watch_url": f"https://www.youtube.com/watch?v={vid_id}",
        })

    return videos
