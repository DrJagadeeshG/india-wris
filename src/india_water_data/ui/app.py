"""FastAPI app for the india-water-data dashboard.

Single-page dashboard:
- Top:    AI resolve box + dataset / state / district / date pickers
- Middle: Plotly time-series chart
- Bottom: Plotly map of station locations + raw records table

HTMX powers all the interactivity — no JS framework, no build step.
Plotly + Tailwind ship via CDN. The whole template is one HTML page +
a fragment for "results".
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from india_water_data.basins import MAJOR_BASINS
from india_water_data.client import WrisClient
from india_water_data.config import Config
from india_water_data.datasets import get_dataset, list_datasets
from india_water_data.locations import STATES_AND_UTS, districts_for

TEMPLATE_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

app = FastAPI(title="india-water-data")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _one_year_ago() -> str:
    return (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> Any:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "datasets": list_datasets(),
            "states": STATES_AND_UTS,
            "basins": MAJOR_BASINS,
            "default_from": _one_year_ago(),
            "default_to": _today(),
        },
    )


@app.get("/api/districts", response_class=HTMLResponse)
def districts_options(request: Request, state: str = "") -> Any:
    """HTMX swap target — returns <option> tags for the picked state."""
    return templates.TemplateResponse(
        request, "options.html", {"items": districts_for(state)}
    )


@app.post("/api/collect", response_class=HTMLResponse)
def collect(
    request: Request,
    dataset: str = Form(...),
    state: str = Form(""),
    district: str = Form(""),
    basin: str = Form(""),
    tributary: str = Form(""),
    agency: str = Form(""),
    from_date: str = Form(..., alias="from"),
    to_date: str = Form(..., alias="to"),
) -> Any:
    """Run a single live API call and render the results fragment."""
    try:
        ds = get_dataset(dataset)
    except KeyError as exc:
        return templates.TemplateResponse(
            request, "error.html", {"message": str(exc)}, status_code=400
        )

    if ds.hierarchy == "admin":
        geo, sub_geo = state, district
    else:
        geo, sub_geo = basin, tributary

    if not geo or not sub_geo:
        return templates.TemplateResponse(
            request, "error.html", {"message": "Pick a location."}, status_code=400
        )

    agency_name = agency or (ds.default_agencies[0] if ds.default_agencies else "")
    cfg = Config.from_env()
    client = WrisClient(cfg)
    resp = client.post_dataset(
        ds.path,
        {
            ds.geo_field: geo,
            ds.sub_geo_field: sub_geo,
            "agencyName": agency_name,
            "startdate": from_date,
            "enddate": to_date,
            "download": "false",
            "page": 0,
            "size": 1000,
        },
    )

    records = (resp or {}).get("data") or []
    api_message = (resp or {}).get("message", "")
    chart_traces, station_points = _build_plotly_data(records)

    return templates.TemplateResponse(
        request,
        "results.html",
        {
            "dataset_name": ds.name,
            "geo": geo,
            "sub_geo": sub_geo,
            "agency": agency_name,
            "from_date": from_date,
            "to_date": to_date,
            "records": records[:200],   # cap displayed table
            "total_records": len(records),
            "api_message": api_message,
            "chart_traces": chart_traces,
            "station_points": station_points,
        },
    )


@app.post("/api/resolve", response_class=HTMLResponse)
def resolve_form(request: Request, text: str = Form(...)) -> Any:
    """Resolve free text and re-render the picker form pre-filled."""
    try:
        from india_water_data.resolver import resolve as resolve_fn
        rq = resolve_fn(text)
    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "error.html",
            {"message": f"Could not resolve: {exc}"},
            status_code=400,
        )

    return templates.TemplateResponse(
        request,
        "form.html",
        {
            "datasets": list_datasets(),
            "states": STATES_AND_UTS,
            "basins": MAJOR_BASINS,
            "default_from": _one_year_ago(),
            "default_to": _today(),
            "selected_dataset": rq.dataset_slug,
            "selected_state": rq.geo if rq.hierarchy == "admin" else "",
            "selected_district": rq.sub_geo if rq.hierarchy == "admin" else "",
            "selected_basin": rq.geo if rq.hierarchy == "basin" else "",
            "selected_tributary": rq.sub_geo if rq.hierarchy == "basin" else "",
            "resolve_notes": rq.notes,
            "resolve_confidence": rq.confidence,
        },
    )


def _build_plotly_data(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Build Plotly trace dicts (one line per station) and a stations list.

    Defensive: WRIS records vary in shape per dataset. We use:
      - dataTime (or 'date') for the x-axis
      - dataValue (or 'value') for the y-axis
      - stationName/stationCode to group + label
      - latitude/longitude for the map
    """
    by_station: dict[str, dict] = {}
    points: list[dict] = []
    seen_stations: set[str] = set()

    for r in records:
        ts = r.get("dataTime") or r.get("date") or r.get("timestamp")
        val = r.get("dataValue") or r.get("value")
        if ts is None or val is None:
            continue
        sname = r.get("stationName") or r.get("stationCode") or "unknown"
        bucket = by_station.setdefault(
            sname,
            {"x": [], "y": [], "type": "scatter", "mode": "lines+markers", "name": sname},
        )
        bucket["x"].append(ts)
        bucket["y"].append(val)

        if sname in seen_stations:
            continue
        lat = r.get("latitude")
        lon = r.get("longitude")
        if lat is not None and lon is not None:
            points.append(
                {
                    "name": sname,
                    "lat": lat,
                    "lon": lon,
                    "code": r.get("stationCode", ""),
                }
            )
            seen_stations.add(sname)

    return list(by_station.values()), points
