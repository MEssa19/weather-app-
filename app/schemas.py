from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, Field, model_validator


# ─── Location ────────────────────────────────────────────────────────────────

class LocationResponse(BaseModel):
    id: int
    query_text: str
    resolved_name: str
    display_name: str | None
    lat: float
    lon: float
    country_code: str | None
    country: str | None
    place_type: str | None
    timezone: str | None
    elevation: float | None
    created_at: datetime

    model_config = {"from_attributes": True}


class LocationSearchResult(BaseModel):
    name: str
    latitude: float
    longitude: float
    country: str | None
    country_code: str | None
    timezone: str | None
    elevation: float | None
    feature_code: str | None
    population: int | None = None


class LocationSearchResponse(BaseModel):
    query: str
    count: int
    results: list[LocationSearchResult]


# ─── Weather Records ─────────────────────────────────────────────────────────

class WeatherRecordCreate(BaseModel):
    location_query: str = Field(..., min_length=2, max_length=500)
    date_start: date
    date_end: date
    notes: str | None = Field(None, max_length=1000)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.date_end < self.date_start:
            raise ValueError("date_end must be after or equal to date_start")
        return self


class WeatherRecordUpdate(BaseModel):
    location_query: str | None = Field(None, min_length=2, max_length=500)
    date_start: date | None = None
    date_end: date | None = None
    notes: str | None = Field(None, max_length=1000)
    user_query: str | None = Field(None, max_length=500)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.date_start and self.date_end:
            if self.date_end < self.date_start:
                raise ValueError("date_end must be after or equal to date_start")
        return self


class WeatherRecordResponse(BaseModel):
    id: int
    location: LocationResponse
    user_query: str
    date_start: date
    date_end: date
    notes: str | None
    temperature: float | None
    feels_like: float | None
    humidity: int | None
    wind_speed: float | None
    wind_direction: int | None
    weather_code: int | None
    weather_desc: str | None
    pressure: float | None
    visibility: float | None
    uv_index: float | None
    precipitation: float | None
    daily_data: dict | None
    api_source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WeatherRecordListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    records: list[WeatherRecordResponse]


class DeleteResponse(BaseModel):
    message: str
    deleted_id: int
    location_cleaned: bool


# ─── Export ──────────────────────────────────────────────────────────────────

class ExportResponse(BaseModel):
    format: str
    filename: str
    content: str
    content_type: str


# ─── Enrichment ──────────────────────────────────────────────────────────────

class YouTubeVideo(BaseModel):
    title: str
    description: str
    thumbnail: str
    channel: str
    video_id: str
    embed_url: str
    watch_url: str


class YouTubeResponse(BaseModel):
    location_id: int
    record_type: str = "youtube"
    videos: list[YouTubeVideo]
    fetched_at: datetime


class MapData(BaseModel):
    embed_url: str
    openstreetmap_url: str
    google_maps_url: str
    coordinates: dict[str, float]
    zoom_recommended: int


class MapResponse(BaseModel):
    location_id: int
    record_type: str = "map"
    data: MapData
    fetched_at: datetime


class AirQualityResponse(BaseModel):
    location_id: int
    record_type: str = "aqi"
    data: dict[str, Any]
    fetched_at: datetime
