import json
import base64
import io
from datetime import datetime
from app.utils.helpers import escape_csv, escape_xml


def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def _today() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d")


def _record_dict(r) -> dict:
    loc = r.location
    return {
        "id": r.id,
        "location": {
            "name": loc.resolved_name,
            "country": loc.country,
            "lat": loc.lat,
            "lon": loc.lon,
        },
        "user_query": r.user_query,
        "date_start": str(r.date_start),
        "date_end": str(r.date_end),
        "notes": r.notes,
        "temperature": r.temperature,
        "feels_like": r.feels_like,
        "humidity": r.humidity,
        "wind_speed": r.wind_speed,
        "wind_direction": r.wind_direction,
        "weather_desc": r.weather_desc,
        "pressure": r.pressure,
        "visibility": r.visibility,
        "uv_index": r.uv_index,
        "precipitation": r.precipitation,
        "daily_data": r.daily_data,
        "api_source": r.api_source,
        "created_at": str(r.created_at),
        "updated_at": str(r.updated_at),
    }


# ─── JSON ────────────────────────────────────────────────────────────────────

def export_json(records: list) -> dict:
    payload = {
        "export_metadata": {
            "generated_at": _now(),
            "format": "json",
            "record_count": len(records),
            "source": "Weather App API",
        },
        "records": [_record_dict(r) for r in records],
    }
    content = json.dumps(payload, indent=2, default=str)
    return {
        "format": "json",
        "filename": f"weather_export_{_today()}.json",
        "content": content,
        "content_type": "application/json",
    }


# ─── CSV ─────────────────────────────────────────────────────────────────────

def export_csv(records: list) -> dict:
    headers = [
        "id", "location_name", "country", "latitude", "longitude",
        "user_query", "date_start", "date_end", "notes",
        "temperature_c", "feels_like_c", "humidity_pct", "wind_speed_kmh",
        "wind_direction", "weather_condition", "pressure_hpa",
        "visibility_m", "uv_index", "precipitation_mm",
        "created_at", "updated_at",
    ]
    rows = [",".join(headers)]
    for r in records:
        loc = r.location
        row = [
            r.id, loc.resolved_name, loc.country, loc.lat, loc.lon,
            r.user_query, r.date_start, r.date_end, r.notes,
            r.temperature, r.feels_like, r.humidity, r.wind_speed,
            r.wind_direction, r.weather_desc, r.pressure,
            r.visibility, r.uv_index, r.precipitation,
            r.created_at, r.updated_at,
        ]
        rows.append(",".join(escape_csv(v) for v in row))
    content = "\n".join(rows)
    return {
        "format": "csv",
        "filename": f"weather_export_{_today()}.csv",
        "content": content,
        "content_type": "text/csv",
    }


# ─── XML ─────────────────────────────────────────────────────────────────────

def export_xml(records: list) -> dict:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<weather-export>",
        "  <metadata>",
        f"    <generated_at>{_now()}</generated_at>",
        f"    <record_count>{len(records)}</record_count>",
        "    <source>Weather App API</source>",
        "  </metadata>",
        "  <records>",
    ]
    for r in records:
        loc = r.location
        parts += [
            f'    <record id="{r.id}">',
            "      <location>",
            f"        <name>{escape_xml(loc.resolved_name)}</name>",
            f"        <country>{escape_xml(loc.country)}</country>",
            f'        <coordinates lat="{loc.lat}" lon="{loc.lon}"/>',
            "      </location>",
            "      <query>",
            f"        <user_input>{escape_xml(r.user_query)}</user_input>",
            f'        <date_range start="{r.date_start}" end="{r.date_end}"/>',
            "      </query>",
            "      <weather>",
            f'        <temperature unit="celsius">{r.temperature}</temperature>',
            f'        <feels_like unit="celsius">{r.feels_like}</feels_like>',
            f'        <humidity unit="percent">{r.humidity}</humidity>',
            f'        <wind_speed unit="kmh">{r.wind_speed}</wind_speed>',
            f"        <condition>{escape_xml(r.weather_desc)}</condition>",
            f'        <pressure unit="hPa">{r.pressure}</pressure>',
            f'        <uv_index>{r.uv_index}</uv_index>',
            f'        <precipitation unit="mm">{r.precipitation}</precipitation>',
            "      </weather>",
            f"      <notes>{escape_xml(r.notes)}</notes>",
            f"      <created_at>{r.created_at}</created_at>",
            "    </record>",
        ]
    parts += ["  </records>", "</weather-export>"]
    content = "\n".join(parts)
    return {
        "format": "xml",
        "filename": f"weather_export_{_today()}.xml",
        "content": content,
        "content_type": "application/xml",
    }


# ─── Markdown ────────────────────────────────────────────────────────────────

def export_markdown(records: list) -> dict:
    parts = [
        "# Weather Data Export",
        "",
        f"**Generated:** {_now()}  ",
        f"**Total Records:** {len(records)}",
        "",
        "---",
        "",
    ]
    for r in records:
        loc = r.location
        parts += [
            f"## {loc.resolved_name}, {loc.country or ''}",
            "",
            f"**Query:** {r.user_query}  ",
            f"**Date Range:** {r.date_start} → {r.date_end}",
            "",
            "### Current Weather",
            "",
            "| Metric | Value |",
            "|---|---|",
            f"| Temperature | {r.temperature} °C |",
            f"| Feels Like | {r.feels_like} °C |",
            f"| Humidity | {r.humidity} % |",
            f"| Wind Speed | {r.wind_speed} km/h |",
            f"| Wind Direction | {r.wind_direction} ° |",
            f"| Condition | {r.weather_desc} |",
            f"| Pressure | {r.pressure} hPa |",
            f"| Visibility | {r.visibility} m |",
            f"| UV Index | {r.uv_index} |",
            f"| Precipitation | {r.precipitation} mm |",
            "",
        ]
        if r.notes:
            parts.append(f"**Notes:** {r.notes}")
            parts.append("")
        parts += [
            f"*Recorded: {r.created_at} | Updated: {r.updated_at}*",
            "",
            "---",
            "",
        ]
    content = "\n".join(parts)
    return {
        "format": "markdown",
        "filename": f"weather_export_{_today()}.md",
        "content": content,
        "content_type": "text/markdown",
    }


# ─── PDF ─────────────────────────────────────────────────────────────────────

def export_pdf(records: list) -> dict:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.units import mm

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=A4)
    W, H = A4

    def new_page():
        c.showPage()
        return H - 20 * mm

    def header():
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15 * mm, H - 15 * mm, "Weather Data Export")
        c.setFont("Helvetica", 9)
        c.drawString(15 * mm, H - 21 * mm, f"Generated: {_now()}  |  Records: {len(records)}")
        c.line(15 * mm, H - 24 * mm, W - 15 * mm, H - 24 * mm)
        return H - 30 * mm

    y = header()

    for r in records:
        loc = r.location
        if y < 50 * mm:
            y = new_page()

        c.setFont("Helvetica-Bold", 12)
        c.drawString(15 * mm, y, f"{loc.resolved_name}, {loc.country or ''}")
        y -= 6 * mm

        c.setFont("Helvetica", 9)
        lines = [
            f"Query: {r.user_query}   |   Date range: {r.date_start} → {r.date_end}",
            f"Temperature: {r.temperature} °C  (feels like {r.feels_like} °C)",
            f"Humidity: {r.humidity}%   Wind: {r.wind_speed} km/h @ {r.wind_direction}°",
            f"Condition: {r.weather_desc}",
            f"Pressure: {r.pressure} hPa   Visibility: {r.visibility} m",
            f"UV Index: {r.uv_index}   Precipitation: {r.precipitation} mm",
            f"Notes: {r.notes or '—'}",
            f"Recorded: {r.created_at}",
        ]
        for line in lines:
            if y < 30 * mm:
                y = new_page()
            c.drawString(18 * mm, y, line)
            y -= 5 * mm

        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(15 * mm, y, W - 15 * mm, y)
        y -= 8 * mm

    c.save()
    pdf_b64 = base64.b64encode(buf.getvalue()).decode()
    return {
        "format": "pdf",
        "filename": f"weather_export_{_today()}.pdf",
        "content": pdf_b64,
        "content_type": "application/pdf",
    }


EXPORTERS = {
    "json": export_json,
    "csv": export_csv,
    "xml": export_xml,
    "markdown": export_markdown,
    "pdf": export_pdf,
}
