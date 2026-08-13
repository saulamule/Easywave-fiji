from __future__ import annotations

import datetime
import csv
import json
import os
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

TDSS_VERSION = "M8"
APP_ROOT = Path("/app")
RUNS_DIR = APP_ROOT / "runs"
CONFIG_PATH = Path(os.environ.get("TDSS_CONFIG", "/app/config/tdss_config.json"))
RUNS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Fiji NTWC TDSS M8")
app.mount("/static", StaticFiles(directory=str(APP_ROOT / "app" / "static")), name="static")
templates = Jinja2Templates(directory=str(APP_ROOT / "app" / "templates"))

DEFAULT_PROJECT_ROOT_WSL = "/mnt/c/Users/saula.mule/Downloads/FJ_TDSS_M6_FIXED"
DEFAULT_EASYWAVE = "/home/saulamule/easywave/bin/easywave"
DEFAULT_GRID = "/home/saulamule/easywave_examples/examples/tst_sp_30s.grd"
DEFAULT_INUNDATION_GRID = "/home/saulamule/easywave_examples/examples/test_sp.grd"
DEFAULT_LOGO = "/home/saulamule/easywave_examples/examples/fiji_seismology_logo.png"

SUVA_NESTING_PROFILE_ID = "suva_target_area_1"
SUVA_NESTING_REGIONS = [
    {
        "id": "R1",
        "name": "Regional propagation",
        "longitude": "170/190",
        "latitude": "-30/-12",
        "lon_min": 170.0,
        "lon_max": 190.0,
        "lat_min": -30.0,
        "lat_max": -12.0,
        "grid_arc_min": 1.0,
        "nx": 1200,
        "ny": 1080,
        "data": "GEBCO_2023",
        "role": "propagation",
        "grid_wsl": DEFAULT_GRID,
        "expected_grid_wsl": "/home/saulamule/easywave_grids/suva/R1_suva_gebco2023_1min.grd",
    },
    {
        "id": "R2",
        "name": "Fiji-Tonga intermediate",
        "longitude": "177/180",
        "latitude": "-19.5/-17",
        "lon_min": 177.0,
        "lon_max": 180.0,
        "lat_min": -19.5,
        "lat_max": -17.0,
        "grid_arc_min": 0.333333,
        "nx": 540,
        "ny": 450,
        "data": "GEBCO_2023",
        "role": "intermediate",
        "grid_wsl": "",
        "expected_grid_wsl": "/home/saulamule/easywave_grids/suva/R2_suva_gebco2023_20sec.grd",
    },
    {
        "id": "R3",
        "name": "Suva approach",
        "longitude": "177.5/178.83333",
        "latitude": "-18.66667/-17.5",
        "lon_min": 177.5,
        "lon_max": 178.83333,
        "lat_min": -18.66667,
        "lat_max": -17.5,
        "grid_arc_min": 0.111111,
        "nx": 720,
        "ny": 630,
        "data": "GEBCO_2023",
        "role": "intermediate",
        "grid_wsl": "",
        "expected_grid_wsl": "/home/saulamule/easywave_grids/suva/R3_suva_gebco2023_6_666sec.grd",
    },
    {
        "id": "R4",
        "name": "Suva coastal/inundation",
        "longitude": "178.33333/178.5",
        "latitude": "-18.25/-18",
        "lon_min": 178.33333,
        "lon_max": 178.5,
        "lat_min": -18.25,
        "lat_max": -18.0,
        "grid_arc_min": 0.037037,
        "nx": 270,
        "ny": 270,
        "data": "GEBCO_2023 + SRTM 1-arc sec",
        "role": "inundation",
        "grid_wsl": DEFAULT_INUNDATION_GRID,
        "expected_grid_wsl": "/home/saulamule/easywave_grids/suva/R4_suva_gebco2023_srtm_2_222sec.grd",
    },
]

DEFAULT_NESTING_PROFILES = {
    SUVA_NESTING_PROFILE_ID: {
        "id": SUVA_NESTING_PROFILE_ID,
        "name": "Suva target area 1",
        "target_area": "Suva",
        "description": "R1-R4 nesting grid system from the Suva inundation modelling design.",
        "active_propagation_region": "R1",
        "active_inundation_region": "R4",
        "regions": SUVA_NESTING_REGIONS,
    }
}

DEFAULT_POIS = """SUVA 178.42 -18.22
LAUTOKA 177.27 -17.36
SIGATOKA 177.50 -18.65
LABASA 179.37 -16.43
LEVUKA 178.83 -17.68
VANUABALAVU -178.95 -17.25
ONOILAU -178.60 -20.68
NUKUALOFA -175.20 -21.14
NEIAFU -173.98 -18.65
PANGAI -174.35 -19.80
NIUATOPUTAPU -173.78 -15.95
EUA -174.95 -21.38
PORTVILA 168.31 -17.73
TANNA 169.22 -19.53
ANEITYUM 169.77 -20.23
"""

TONGA_M85_SCENARIO = {
    "name": "Tonga Mw8.5 operational test",
    "lat": -19.22,
    "lon": -173.89,
    "mw": 8.5,
    "depth_km": 12,
    "strike": 205,
    "dip": 45,
    "rake": 90,
    "length_km": 305.49,
    "width_km": 101.16,
    "slip_m": 4.47,
    "mechanism": "reverse",
    "source_type": "earthquake",
}

HISTORICAL_SCENARIOS = [
    TONGA_M85_SCENARIO,
    {"name": "2022 Hunga Tonga screening", "lat": -20.55, "lon": -175.38, "mw": 8.1, "depth_km": 12, "strike": 205, "dip": 45, "rake": 90, "length_km": 305, "width_km": 101, "slip_m": 4.47, "mechanism": "reverse"},
    {"name": "2009 Samoa screening", "lat": -15.49, "lon": -172.10, "mw": 8.1, "depth_km": 18, "strike": 345, "dip": 18, "rake": 90, "length_km": 280, "width_km": 90, "slip_m": 4.2, "mechanism": "reverse"},
    {"name": "South Fiji basin Mw7.8 screening", "lat": -22.00, "lon": 179.20, "mw": 7.8, "depth_km": 20, "strike": 40, "dip": 25, "rake": 90, "length_km": 170, "width_km": 70, "slip_m": 3.0, "mechanism": "reverse"},
]

VOLCANO_SCENARIOS = [
    {"name": "Matthew Hunter Vanuatu screening", "lat": -22.40, "lon": 172.05, "mw": 7.6, "depth_km": 8, "strike": 330, "dip": 35, "rake": 90, "length_km": 130, "width_km": 55, "slip_m": 2.5, "mechanism": "reverse"},
    {"name": "Nabukelevu Kadavu screening", "lat": -19.13, "lon": 177.98, "mw": 7.3, "depth_km": 5, "strike": 120, "dip": 35, "rake": 90, "length_km": 90, "width_km": 35, "slip_m": 1.8, "mechanism": "reverse"},
    {"name": "Yasur Vanuatu screening", "lat": -19.52, "lon": 169.43, "mw": 7.5, "depth_km": 6, "strike": 320, "dip": 35, "rake": 90, "length_km": 120, "width_km": 45, "slip_m": 2.2, "mechanism": "reverse"},
]

SEISCOMP_SAMPLE_EVENTS = [
    {"event_id": "sc2026_fiji_test_001", "lat": -18.20, "lon": 178.40, "mw": 7.8, "depth_km": 18, "strike": 205, "dip": 25, "rake": 90, "length_km": 170, "width_km": 70, "slip_m": 3.0, "mechanism": "reverse"},
    {"event_id": "sc2026_tonga_test_001", "lat": -20.55, "lon": -175.38, "mw": 8.1, "depth_km": 12, "strike": 205, "dip": 45, "rake": 90, "length_km": 305, "width_km": 101, "slip_m": 4.47, "mechanism": "reverse"},
    {"event_id": "sc2026_vanuatu_test_001", "lat": -22.40, "lon": 172.05, "mw": 7.6, "depth_km": 10, "strike": 330, "dip": 35, "rake": 90, "length_km": 130, "width_km": 55, "slip_m": 2.5, "mechanism": "reverse"},
]

MAP_POIS = [
    {"name": "Suva", "lat": -18.22, "lon": 178.42, "type": "Fiji POI"},
    {"name": "Lautoka", "lat": -17.36, "lon": 177.27, "type": "Fiji POI"},
    {"name": "Sigatoka", "lat": -18.65, "lon": 177.50, "type": "Fiji POI"},
    {"name": "Labasa", "lat": -16.43, "lon": 179.37, "type": "Fiji POI"},
    {"name": "Levuka", "lat": -17.68, "lon": 178.83, "type": "Fiji POI"},
    {"name": "Vanua Balavu", "lat": -17.25, "lon": -178.95, "type": "Fiji POI"},
    {"name": "Ono-i-Lau", "lat": -20.68, "lon": -178.60, "type": "Fiji POI"},
    {"name": "Nuku'alofa", "lat": -21.14, "lon": -175.20, "type": "Tonga POI"},
    {"name": "Neiafu", "lat": -18.65, "lon": -173.98, "type": "Tonga POI"},
    {"name": "Pangai", "lat": -19.80, "lon": -174.35, "type": "Tonga POI"},
    {"name": "Niuatoputapu", "lat": -15.95, "lon": -173.78, "type": "Tonga POI"},
    {"name": "Eua", "lat": -21.38, "lon": -174.95, "type": "Tonga POI"},
    {"name": "Port Vila", "lat": -17.73, "lon": 168.31, "type": "Vanuatu POI"},
    {"name": "Tanna", "lat": -19.53, "lon": 169.22, "type": "Vanuatu POI"},
    {"name": "Aneityum", "lat": -20.23, "lon": 169.77, "type": "Vanuatu POI"},
]

MAP_VOLCANOES = [
    {"name": "Nabukelevu / Mt Washington", "lat": -19.13, "lon": 177.98, "country": "Fiji", "source_type": "volcano"},
    {"name": "Hunga Tonga-Hunga Ha'apai", "lat": -20.55, "lon": -175.38, "country": "Tonga", "source_type": "volcano"},
    {"name": "Tofua", "lat": -19.75, "lon": -175.07, "country": "Tonga", "source_type": "volcano"},
    {"name": "Yasur", "lat": -19.52, "lon": 169.43, "country": "Vanuatu", "source_type": "volcano"},
    {"name": "Matthew / Hunter corridor", "lat": -22.40, "lon": 172.05, "country": "Vanuatu", "source_type": "volcano"},
    {"name": "Ambrym", "lat": -16.25, "lon": 168.12, "country": "Vanuatu", "source_type": "volcano"},
]

MAP_STATIONS = [
    {"name": "SUV1 / Suva", "lat": -18.13, "lon": 178.45, "type": "Seismic"},
    {"name": "KADA / Kadavu", "lat": -19.05, "lon": 178.15, "type": "Seismic"},
    {"name": "TAVE / Taveuni", "lat": -16.83, "lon": -179.97, "type": "Seismic"},
    {"name": "LKBA / Lakeba", "lat": -18.20, "lon": -178.80, "type": "Seismic"},
    {"name": "Suva Tide Gauge", "lat": -18.13, "lon": 178.43, "type": "Tide gauge"},
    {"name": "Rotuma Tide Gauge", "lat": -12.50, "lon": 177.05, "type": "Tide gauge"},
]

MAP_SOURCES = [
    {
        "name": TONGA_M85_SCENARIO["name"],
        "lat": TONGA_M85_SCENARIO["lat"],
        "lon": TONGA_M85_SCENARIO["lon"],
        "type": "Earthquake source",
        "source_type": "earthquake",
        "mw": TONGA_M85_SCENARIO["mw"],
        "depth_km": TONGA_M85_SCENARIO["depth_km"],
        "strike": TONGA_M85_SCENARIO["strike"],
        "dip": TONGA_M85_SCENARIO["dip"],
        "rake": TONGA_M85_SCENARIO["rake"],
        "length_km": TONGA_M85_SCENARIO["length_km"],
        "width_km": TONGA_M85_SCENARIO["width_km"],
        "slip_m": TONGA_M85_SCENARIO["slip_m"],
    }
]


def utc_now() -> str:
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def now_id() -> str:
    return datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")


def normalize_lon(lon: float) -> float:
    while lon > 180:
        lon -= 360
    while lon < -180:
        lon += 360
    return round(lon, 6)


def display_lon(lon: float) -> float:
    """Return a dateline-aware longitude for the Fiji-Tonga-Vanuatu map view."""
    while lon < 160:
        lon += 360
    while lon > 200:
        lon -= 360
    return round(lon, 6)


def point_feature(item: dict, layer: str) -> dict:
    properties = dict(item)
    properties["layer"] = layer
    properties["model_lon"] = normalize_lon(float(item["lon"]))
    properties["display_lon"] = display_lon(float(item["lon"]))
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [properties["display_lon"], float(item["lat"])]},
        "properties": properties,
    }


def build_map_geojson() -> dict:
    features = []
    features.extend(point_feature(item, "poi") for item in MAP_POIS)
    features.extend(point_feature(item, "volcano") for item in MAP_VOLCANOES)
    features.extend(point_feature(item, "station") for item in MAP_STATIONS)
    features.extend(point_feature(item, "source") for item in MAP_SOURCES)
    return {"type": "FeatureCollection", "features": features}


def safe_slug(value: str, fallback: str = "scenario", max_len: int = 48) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip()).strip("_")
    return (cleaned or fallback)[:max_len]


def read_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text())
        except Exception:
            return {}
    return {}


def cfg_value(cfg: dict, key: str, default: str | int | bool) -> str | int | bool:
    value = cfg.get(key)
    return default if value in (None, "") else value


def as_bool(value, default: bool = False) -> bool:
    if value in (None, ""):
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on", "y"}


def _merge_region(default_region: dict, override_region: dict | None = None) -> dict:
    merged = dict(default_region)
    if override_region:
        merged.update({key: value for key, value in override_region.items() if value not in (None, "")})
    return merged


def nesting_profiles(cfg: dict) -> dict:
    profiles = json.loads(json.dumps(DEFAULT_NESTING_PROFILES))
    configured = cfg.get("nesting_profiles") or {}
    for profile_id, profile in configured.items():
        base = profiles.get(profile_id, {"id": profile_id, "regions": []})
        merged = dict(base)
        merged.update({key: value for key, value in profile.items() if key != "regions" and value not in (None, "")})
        default_regions = {region["id"]: region for region in base.get("regions", [])}
        configured_regions = {region.get("id"): region for region in profile.get("regions", []) if region.get("id")}
        ordered_ids = list(default_regions)
        ordered_ids.extend(region_id for region_id in configured_regions if region_id not in default_regions)
        merged["regions"] = [
            _merge_region(default_regions.get(region_id, {"id": region_id}), configured_regions.get(region_id))
            for region_id in ordered_ids
        ]
        profiles[profile_id] = merged
    return profiles


def get_nesting_profile(cfg: dict, profile_id: str | None = None) -> dict:
    profiles = nesting_profiles(cfg)
    selected = profile_id or str(cfg_value(cfg, "default_nesting_profile", SUVA_NESTING_PROFILE_ID))
    return profiles.get(selected) or profiles[SUVA_NESTING_PROFILE_ID]


def get_nesting_region(profile: dict, region_id: str | None = None, role: str | None = None) -> dict:
    regions = profile.get("regions", [])
    if region_id:
        for region in regions:
            if region.get("id") == region_id:
                return region
    if role:
        for region in regions:
            if region.get("role") == role:
                return region
    return regions[0] if regions else {}


def region_grid_path(region: dict) -> str:
    return str(region.get("grid_wsl") or region.get("fallback_grid_wsl") or region.get("expected_grid_wsl") or "")


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n")


def read_json(path: Path, default: dict | None = None) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:
        return default or {}


def write_status(run_dir: Path, status: str, message: str = "", easywave_state: str = "not_started") -> None:
    write_json(run_dir / "status.json", {
        "status": status,
        "easywave_state": easywave_state,
        "message": message,
        "updated_utc": utc_now(),
    })


def infer_progress(run_dir: Path, scenario: dict) -> dict:
    duration = int(scenario.get("duration_min") or 180) * 60
    ssh_files = sorted(run_dir.glob("eWave.2D.*.ssh"))
    latest_seconds = 0
    for file_path in ssh_files:
        try:
            latest_seconds = max(latest_seconds, int(file_path.stem.split(".")[-1]))
        except Exception:
            pass
    pct = 0 if duration <= 0 else min(100, round((latest_seconds / duration) * 100))
    return {"ssh_count": len(ssh_files), "latest_seconds": latest_seconds, "target_seconds": duration, "percent": pct}


def _file_names(path: Path) -> set[str]:
    if not path.exists() or not path.is_dir():
        return set()
    return {p.name for p in path.iterdir() if p.is_file()}


def _has_maps(names: set[str]) -> bool:
    png_ready = any(name.lower().endswith(".png") for name in names)
    return png_ready or "map_preview.png" in names or "max_wave_map.png" in names or "eWave.2D.png" in names


def classify_products(run_dir: Path) -> dict:
    names = _file_names(run_dir)
    inundation_names = _file_names(run_dir / "inundation")
    return {
        "scenario_json": "scenario.json" in names,
        "scenario_poi": "scenario.poi" in names,
        "okada_initial_surface": "okada_initial_surface.grd" in names,
        "poi_summary": "eWave.poi.summary" in names or "poi_wave_summary.csv" in names,
        "max_wave_grid": "eWave.2D.sshmax" in names,
        "simulation_video": "simulation.mp4" in names,
        "bulletin_draft": "bulletin_draft.txt" in names,
        "warning_bulletin": "warning_bulletin.txt" in names or "warning_bulletin.html" in names,
        "maps": _has_maps(names),
        "inundation_okada_initial_surface": "okada_initial_surface.grd" in inundation_names,
        "inundation_poi_summary": "eWave.poi.summary" in inundation_names or "poi_wave_summary.csv" in inundation_names or "inundation_poi_wave_summary.csv" in names,
        "inundation_max_wave_grid": "eWave.2D.sshmax" in inundation_names,
        "inundation_simulation_video": "simulation.mp4" in inundation_names,
        "inundation_maps": _has_maps(inundation_names),
        "run_log": "tdss_wsl_run.log" in names or "easywave_run.log" in names,
    }


def _parse_float(value, default: Optional[float] = None) -> Optional[float]:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        number = float(text)
    except ValueError:
        return default
    if number != number or number in {float("inf"), float("-inf")}:
        return default
    return number


def _poi_threat_level(max_wave_m: Optional[float], note: str = "") -> tuple[int, str]:
    if note:
        return (4, "REVIEW REQUIRED")
    if max_wave_m is None:
        return (4, "REVIEW REQUIRED")
    if max_wave_m >= 3.0:
        return (5, "TSUNAMI WARNING")
    if max_wave_m >= 1.0:
        return (4, "TSUNAMI WATCH")
    if max_wave_m >= 0.3:
        return (3, "TSUNAMI ADVISORY")
    if max_wave_m >= 0.05:
        return (2, "INFORMATION STATEMENT")
    return (1, "NO SIGNIFICANT THREAT")


def _read_poi_warning_rows(run_dir: Path) -> list[dict]:
    candidates = [
        run_dir / "inundation" / "poi_wave_summary.csv",
        run_dir / "inundation_poi_wave_summary.csv",
        run_dir / "poi_wave_summary.csv",
    ]
    csv_path = next((path for path in candidates if path.exists()), None)
    if not csv_path:
        return []

    rows = []
    with csv_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
        for row in csv.DictReader(handle):
            poi = (row.get("poi") or row.get("ID") or row.get("name") or "UNKNOWN").strip()
            eta = _parse_float(row.get("eta_min_easywave") or row.get("arrival_min") or row.get("eta_min"))
            max_wave = _parse_float(row.get("max_wave_m_easywave") or row.get("max_wave_m") or row.get("EWH"))
            note = (row.get("note") or "").strip()
            score, level = _poi_threat_level(max_wave, note)
            rows.append({
                "poi": poi,
                "eta_min": eta,
                "max_wave_m": max_wave,
                "level": level,
                "score": score,
                "note": note,
            })
    return sorted(rows, key=lambda item: (-item["score"], item["poi"]))


def _build_warning_bulletin(run_dir: Path) -> list[str]:
    scenario = read_json(run_dir / "scenario.json", {})
    rows = _read_poi_warning_rows(run_dir)
    highest = max((row["score"] for row in rows), default=1)
    level_by_score = {
        5: "TSUNAMI WARNING",
        4: "REVIEW REQUIRED",
        3: "TSUNAMI ADVISORY",
        2: "INFORMATION STATEMENT",
        1: "NO SIGNIFICANT THREAT",
    }
    overall = level_by_score.get(highest, "REVIEW REQUIRED")
    if not rows:
        overall = "PENDING MODEL OUTPUTS"

    source_line = (
        f"{scenario.get('source_type', 'source')} Mw {scenario.get('mw', '')}, "
        f"lat {scenario.get('lat', '')}, lon {scenario.get('model_lon', scenario.get('lon', ''))}, "
        f"depth {scenario.get('depth_km', '')} km"
    )
    mechanism_line = (
        f"Strike/Dip/Rake {scenario.get('strike', '')}/{scenario.get('dip', '')}/{scenario.get('rake', '')}; "
        f"Length/Width {scenario.get('length_km', '')}/{scenario.get('width_km', '')} km; "
        f"Slip {scenario.get('slip_m', '')} m"
    )

    text_lines = [
        "FIJI NTWC DRAFT WARNING BULLETIN",
        "FOR DUTY OFFICER REVIEW - NOT FOR AUTOMATIC PUBLIC RELEASE",
        f"Generated UTC: {utc_now()}",
        f"Run: {run_dir.name}",
        f"Scenario: {scenario.get('name', '')}",
        f"Overall draft level: {overall}",
        f"Source: {source_line}",
        f"Mechanism: {mechanism_line}",
        "",
        "POI threat summary:",
    ]
    if rows:
        text_lines.append("POI, ETA min, Max wave m, Draft level, Note")
        for row in rows:
            eta = "" if row["eta_min"] is None else f"{row['eta_min']:.1f}"
            max_wave = "" if row["max_wave_m"] is None else f"{row['max_wave_m']:.2f}"
            note = row["note"].replace("\n", " ")
            text_lines.append(f"{row['poi']}, {eta}, {max_wave}, {row['level']}, {note}")
    else:
        text_lines.append("POI summary not available yet. Run EasyWave and refresh products.")
    text_lines.extend([
        "",
        "Operational checks before issue:",
        "1. Confirm source parameters from SeisComP/GAPS and duty officer procedure.",
        "2. Review POIs marked REVIEW REQUIRED before using the draft level.",
        "3. Compare model output with tide gauge observations and official thresholds.",
        "4. Issue the final bulletin only after authorised Fiji NTWC review.",
    ])

    html_row_lines = []
    for row in rows:
        eta_html = "" if row["eta_min"] is None else f"{row['eta_min']:.1f}"
        max_wave_html = "" if row["max_wave_m"] is None else f"{row['max_wave_m']:.2f}"
        html_row_lines.append(
            "<tr>"
            f"<td>{row['poi']}</td>"
            f"<td>{eta_html}</td>"
            f"<td>{max_wave_html}</td>"
            f"<td>{row['level']}</td>"
            f"<td>{row['note']}</td>"
            "</tr>"
        )
    html_rows = "\n".join(html_row_lines)
    if not html_rows:
        html_rows = "<tr><td colspan=\"5\">POI summary not available yet.</td></tr>"

    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Fiji NTWC Draft Warning Bulletin</title>
<style>body{{font-family:Arial,sans-serif;margin:28px;line-height:1.4}} .level{{font-size:24px;font-weight:bold;color:#8b0000}} table{{border-collapse:collapse;width:100%;margin-top:16px}} th,td{{border:1px solid #ccc;padding:8px;text-align:left}} th{{background:#f1f5f9}} .review{{background:#fff3cd;padding:10px;border-left:4px solid #d97706}}</style>
</head><body>
<h1>Fiji NTWC Draft Warning Bulletin</h1>
<div class="review">For Duty Officer Review - not for automatic public release.</div>
<p><strong>Generated UTC:</strong> {utc_now()}<br>
<strong>Run:</strong> {run_dir.name}<br>
<strong>Scenario:</strong> {scenario.get('name', '')}</p>
<p class="level">{overall}</p>
<p><strong>Source:</strong> {source_line}<br><strong>Mechanism:</strong> {mechanism_line}</p>
<h2>POI Threat Summary</h2>
<table><tr><th>POI</th><th>ETA min</th><th>Max wave m</th><th>Draft level</th><th>Note</th></tr>{html_rows}</table>
<h2>Operational Checks</h2>
<ol><li>Confirm source parameters from SeisComP/GAPS and duty officer procedure.</li><li>Review POIs marked REVIEW REQUIRED before using the draft level.</li><li>Compare model output with tide gauge observations and official thresholds.</li><li>Issue the final bulletin only after authorised Fiji NTWC review.</li></ol>
</body></html>
"""
    (run_dir / "warning_bulletin.txt").write_text("\n".join(text_lines) + "\n", encoding="utf-8")
    (run_dir / "warning_bulletin.html").write_text(html, encoding="utf-8")
    return ["warning_bulletin.txt", "warning_bulletin.html"]


def _poi_names_from_list(path: Path) -> list[str]:
    if not path.exists():
        return []
    names = []
    for line in path.read_text(errors="ignore").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        names.append(text.split()[0])
    return names


def _stage_product_quality(stage_dir: Path, label: str) -> dict:
    flags = []
    poi_nonfinite = []
    poi_notes = []
    csv_path = stage_dir / "poi_wave_summary.csv"
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
            for row in csv.DictReader(handle):
                name = row.get("poi") or row.get("ID") or "UNKNOWN"
                note = (row.get("note") or "").strip()
                max_wave = (row.get("max_wave_m_easywave") or row.get("EWH") or "").strip().lower()
                if note:
                    poi_notes.append(name)
                if "non-finite" in note.lower() or max_wave in {"inf", "+inf", "-inf", "nan"}:
                    poi_nonfinite.append(name)

    omitted = _poi_names_from_list(stage_dir / "poi_omitted_outside_grid.lst")
    rejected = _poi_names_from_list(stage_dir / "poi_rejected.lst")

    if poi_nonfinite:
        flags.append({
            "level": "warning",
            "title": f"{label}: POI values need review",
            "message": f"{len(poi_nonfinite)} POI(s) have non-finite EasyWave values. Use deeper/offshore POIs or a better local grid before operational interpretation.",
            "items": poi_nonfinite,
        })
    if omitted:
        flags.append({
            "level": "warning",
            "title": f"{label}: POIs outside grid",
            "message": f"{len(omitted)} POI(s) are outside the selected bathymetry grid and were omitted.",
            "items": omitted,
        })
    if rejected:
        flags.append({
            "level": "warning",
            "title": f"{label}: POIs rejected",
            "message": f"{len(rejected)} POI(s) were rejected during normalization.",
            "items": rejected,
        })
    if poi_notes and not poi_nonfinite:
        flags.append({
            "level": "info",
            "title": f"{label}: POI notes present",
            "message": f"{len(poi_notes)} POI row(s) contain notes in the summary.",
            "items": poi_notes,
        })

    return {
        "ok": not flags,
        "flags": flags,
        "counts": {
            "poi_nonfinite": len(poi_nonfinite),
            "poi_omitted_outside_grid": len(omitted),
            "poi_rejected": len(rejected),
        },
    }


def product_quality(run_dir: Path) -> dict:
    propagation = _stage_product_quality(run_dir, "Propagation")
    stages = {"propagation": propagation}
    all_flags = list(propagation["flags"])
    counts = dict(propagation["counts"])

    inundation_dir = run_dir / "inundation"
    if inundation_dir.exists():
        inundation = _stage_product_quality(inundation_dir, "Inundation")
        stages["inundation"] = inundation
        all_flags.extend(inundation["flags"])
        for key, value in inundation["counts"].items():
            counts[f"inundation_{key}"] = value

    return {
        "ok": not all_flags,
        "flags": all_flags,
        "counts": counts,
        "stages": stages,
    }


def infer_run_status(run_dir: Path) -> dict:
    scenario = read_json(run_dir / "scenario.json", {})
    status = read_json(run_dir / "status.json", {"status": "created", "easywave_state": "not_started"})
    progress = infer_progress(run_dir, scenario)
    status["progress"] = progress
    products = classify_products(run_dir)
    quality = product_quality(run_dir)
    status["quality"] = quality
    propagation_ready = products["max_wave_grid"] and products["poi_summary"]
    inundation_ready = products.get("inundation_max_wave_grid") and products.get("inundation_poi_summary")
    if propagation_ready or inundation_ready:
        status["status"] = "completed" if quality["ok"] else "completed_needs_review"
        status["easywave_state"] = "completed"
        if quality["ok"]:
            if inundation_ready:
                status["message"] = "Propagation and coastal/inundation products detected. Product review is ready."
            else:
                status["message"] = "Propagation products detected. Product review is ready."
        else:
            warning_count = sum(quality["counts"].values())
            stage_note = "including coastal/inundation" if inundation_ready else "from propagation"
            status["message"] = f"EasyWave completed with {warning_count} POI/grid quality warning(s) {stage_note}. Review products before use."
        status["progress"]["percent"] = 100
    elif progress["ssh_count"] > 0:
        status["status"] = "running_or_partial"
        status["easywave_state"] = "outputs_present"
        status["message"] = f"EasyWave SSH outputs detected. Latest model time {progress['latest_seconds']} seconds."
    return status


def list_runs() -> list[dict]:
    runs = []
    for run_dir in sorted(RUNS_DIR.iterdir(), reverse=True):
        if not run_dir.is_dir():
            continue
        scenario = read_json(run_dir / "scenario.json", {})
        status = infer_run_status(run_dir)
        files = [x for x in run_dir.iterdir() if x.is_file()]
        runs.append({
            "id": run_dir.name,
            "status": status.get("status", "created"),
            "easywave_state": status.get("easywave_state", ""),
            "progress": status.get("progress", {}),
            "scenario": scenario,
            "files": len(files),
            "size_mb": round(sum(x.stat().st_size for x in files) / 1024 / 1024, 1),
            "products": classify_products(run_dir),
            "quality": status.get("quality", {}),
        })
    return runs


def project_paths(cfg: dict, scenario: dict | None = None, run_id: str | None = None) -> dict:
    scenario = scenario or {}
    project_root = str(cfg_value(cfg, "project_root_wsl", DEFAULT_PROJECT_ROOT_WSL))
    profile_id = str(scenario.get("nesting_profile") or cfg_value(cfg, "default_nesting_profile", SUVA_NESTING_PROFILE_ID))
    profile = get_nesting_profile(cfg, profile_id)
    propagation_region_id = str(
        scenario.get("propagation_region")
        or cfg_value(cfg, "default_propagation_region", profile.get("active_propagation_region", "R1"))
    )
    inundation_region_id = str(
        scenario.get("inundation_region")
        or cfg_value(cfg, "default_inundation_region", profile.get("active_inundation_region", "R4"))
    )
    propagation_region = get_nesting_region(profile, propagation_region_id, "propagation")
    inundation_region = get_nesting_region(profile, inundation_region_id, "inundation")
    profile_propagation_grid = region_grid_path(propagation_region)
    profile_inundation_grid = region_grid_path(inundation_region)
    propagation_grid = str(
        scenario.get("propagation_grid_wsl")
        or scenario.get("grid_wsl")
        or profile_propagation_grid
        or cfg_value(cfg, "default_propagation_grid_wsl", cfg_value(cfg, "default_grid_wsl", DEFAULT_GRID))
    )
    inundation_grid = str(
        scenario.get("inundation_grid_wsl")
        or profile_inundation_grid
        or cfg_value(cfg, "default_inundation_grid_wsl", DEFAULT_INUNDATION_GRID)
    )
    return {
        "project_root_wsl": project_root,
        "run_folder_wsl": f"{project_root}/runs/{run_id}" if run_id else "",
        "easywave_executable_wsl": str(cfg_value(cfg, "easywave_executable_wsl", DEFAULT_EASYWAVE)),
        "grid_wsl": propagation_grid,
        "propagation_grid_wsl": propagation_grid,
        "inundation_grid_wsl": inundation_grid,
        "nested_enabled": as_bool(scenario.get("nested_enabled"), as_bool(cfg.get("default_nested_enabled"), True)),
        "nesting_profile": profile.get("id", profile_id),
        "nesting_profile_name": profile.get("name", profile_id),
        "propagation_region": propagation_region.get("id", propagation_region_id),
        "propagation_region_metadata": propagation_region,
        "inundation_region": inundation_region.get("id", inundation_region_id),
        "inundation_region_metadata": inundation_region,
        "logo_wsl": str(cfg_value(cfg, "default_logo_wsl", DEFAULT_LOGO)),
    }


def make_wsl_runner(run_dir: Path, scenario: dict, cfg: dict) -> None:
    paths = project_paths(cfg, scenario, run_dir.name)
    duration = int(scenario.get("duration_min") or cfg.get("default_duration_min", 180))
    progress = int(scenario.get("progress_min") or cfg.get("default_progress_min", 10))
    propagation = int(scenario.get("propagation_min") or cfg.get("default_propagation_min", 5))
    inundation_duration = int(scenario.get("inundation_duration_min") or cfg.get("default_inundation_duration_min", 60))
    inundation_progress = int(scenario.get("inundation_progress_min") or cfg.get("default_inundation_progress_min", 5))
    inundation_propagation = int(scenario.get("inundation_propagation_min") or cfg.get("default_inundation_propagation_min", 5))
    src_grid = f"{paths['run_folder_wsl']}/okada_initial_surface.grd"
    inundation_src_grid = f"{paths['run_folder_wsl']}/inundation/okada_initial_surface.grd"
    compute_video_flag = "--no-video"
    nested_block = ""

    if paths["nested_enabled"]:
        nested_block = f"""
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "inundation_okada_source_generation",
  "message": "Creating high-resolution coastal/inundation Okada source grid.",
  "updated_utc": "{utc_now()}"
}}
EOF
INUNDATION_DIR="$RUN_DIR/inundation"
mkdir -p "$INUNDATION_DIR"
cp "$RUN_DIR/scenario.poi" "$INUNDATION_DIR/scenario.poi" 2>/dev/null || true
echo "[TDSS {TDSS_VERSION}] Starting coastal/inundation stage with grid: {paths['inundation_grid_wsl']}" | tee -a "$RUN_DIR/tdss_wsl_run.log"
python3 engine/okada/okada_source.py \\
  --grid '{paths['inundation_grid_wsl']}' \\
  --output '{inundation_src_grid}' \\
  --lon '{scenario['model_lon']}' --lat '{scenario['lat']}' --depth-km '{scenario['depth_km']}' \\
  --strike '{scenario['strike']}' --dip '{scenario['dip']}' --rake '{scenario['rake']}' \\
  --mw '{scenario['mw']}' --mechanism '{scenario.get('mechanism', 'reverse')}' \\
  --length-km '{scenario['length_km']}' --width-km '{scenario['width_km']}' --slip-m '{scenario['slip_m']}' 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log"
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "inundation_easywave_running",
  "message": "High-resolution coastal/inundation EasyWave execution started.",
  "updated_utc": "{utc_now()}"
}}
EOF
set +e
python3 engine/easywave/run_volcano_tsunami.py run \\
  --easywave '{paths['easywave_executable_wsl']}' \\
  --grid '{paths['inundation_grid_wsl']}' \\
  --poi "$INUNDATION_DIR/scenario.poi" \\
  --run-dir "$INUNDATION_DIR" \\
  --source-grid '{inundation_src_grid}' \\
  --duration-min '{inundation_duration}' --progress-min '{inundation_progress}' --propagation-min '{inundation_propagation}' \\
  --video "$INUNDATION_DIR/simulation.mp4" --logo '{paths['logo_wsl']}' {compute_video_flag} 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log"
INUNDATION_STATUS=${{PIPESTATUS[0]}}
set -e
python3 engine/products/summarize_poi_run.py "$INUNDATION_DIR" 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "inundation_rendering_products",
  "message": "Rendering high-resolution coastal/inundation maps, MP4, and POI products.",
  "updated_utc": "{utc_now()}"
}}
EOF
python3 engine/easywave/run_volcano_tsunami.py render \\
  --grid '{paths['inundation_grid_wsl']}' \\
  --poi "$INUNDATION_DIR/fiji_tonga_normalized.poi" \\
  --run-dir "$INUNDATION_DIR" \\
  --video "$INUNDATION_DIR/simulation.mp4" \\
  --logo '{paths['logo_wsl']}' \\
  --color-limit-m 1.0 --max-abs-m 20.0 --fps 8 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
python3 engine/products/summarize_poi_run.py "$INUNDATION_DIR" 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
cp "$INUNDATION_DIR/poi_wave_summary.csv" "$RUN_DIR/inundation_poi_wave_summary.csv" 2>/dev/null || true
cp "$INUNDATION_DIR/poi_wave_summary.md" "$RUN_DIR/inundation_poi_wave_summary.md" 2>/dev/null || true
cp "$INUNDATION_DIR/eWave.poi.summary" "$RUN_DIR/inundation_eWave.poi.summary" 2>/dev/null || true
if [ "$INUNDATION_STATUS" -ne 0 ]; then
  echo "[TDSS {TDSS_VERSION}] Inundation EasyWave exited with status $INUNDATION_STATUS; products were collected from available outputs." | tee -a "$RUN_DIR/tdss_wsl_run.log"
fi
"""
    else:
        nested_block = f"""
echo "[TDSS {TDSS_VERSION}] Coastal/inundation stage disabled for this run." | tee -a "$RUN_DIR/tdss_wsl_run.log"
"""

    script = f"""#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT='{paths['project_root_wsl']}'
RUN_DIR='{paths['run_folder_wsl']}'
cd "$PROJECT_ROOT"
echo "[TDSS {TDSS_VERSION}] Project root: $PROJECT_ROOT" | tee "$RUN_DIR/tdss_wsl_run.log"
echo "[TDSS {TDSS_VERSION}] Run folder: $RUN_DIR" | tee -a "$RUN_DIR/tdss_wsl_run.log"
echo "[TDSS {TDSS_VERSION}] Propagation grid: {paths['propagation_grid_wsl']}" | tee -a "$RUN_DIR/tdss_wsl_run.log"
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "okada_source_generation",
  "message": "Creating Okada source grid.",
  "updated_utc": "{utc_now()}"
}}
EOF
python3 engine/okada/okada_source.py \\
  --grid '{paths['propagation_grid_wsl']}' \\
  --output '{src_grid}' \\
  --lon '{scenario['model_lon']}' --lat '{scenario['lat']}' --depth-km '{scenario['depth_km']}' \\
  --strike '{scenario['strike']}' --dip '{scenario['dip']}' --rake '{scenario['rake']}' \\
  --mw '{scenario['mw']}' --mechanism '{scenario.get('mechanism', 'reverse')}' \\
  --length-km '{scenario['length_km']}' --width-km '{scenario['width_km']}' --slip-m '{scenario['slip_m']}' 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log"
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "easywave_running",
  "message": "EasyWave execution started. Refresh the TDSS run page to view file-based progress.",
  "updated_utc": "{utc_now()}"
}}
EOF
set +e
python3 engine/easywave/run_volcano_tsunami.py run \\
  --easywave '{paths['easywave_executable_wsl']}' \\
  --grid '{paths['propagation_grid_wsl']}' \\
  --poi "$RUN_DIR/scenario.poi" \\
  --run-dir "$RUN_DIR" \\
  --source-grid '{src_grid}' \\
  --duration-min '{duration}' --progress-min '{progress}' --propagation-min '{propagation}' \\
  --video "$RUN_DIR/simulation.mp4" --logo '{paths['logo_wsl']}' {compute_video_flag} 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log"
EASYWAVE_STATUS=${{PIPESTATUS[0]}}
set -e
python3 engine/products/summarize_poi_run.py "$RUN_DIR" 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "running",
  "easywave_state": "rendering_products",
  "message": "EasyWave outputs detected. Rendering maps, MP4, and refreshed POI products.",
  "updated_utc": "{utc_now()}"
}}
EOF
python3 engine/easywave/run_volcano_tsunami.py render \\
  --grid '{paths['propagation_grid_wsl']}' \\
  --poi "$RUN_DIR/fiji_tonga_normalized.poi" \\
  --run-dir "$RUN_DIR" \\
  --video "$RUN_DIR/simulation.mp4" \\
  --logo '{paths['logo_wsl']}' \\
  --color-limit-m 1.0 --max-abs-m 20.0 --fps 8 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
python3 engine/products/summarize_poi_run.py "$RUN_DIR" 2>&1 | tee -a "$RUN_DIR/tdss_wsl_run.log" || true
{nested_block}
cat > "$RUN_DIR/status.json" <<'EOF'
{{
  "status": "completed",
  "easywave_state": "completed",
  "message": "WSL propagation plus coastal/inundation workflow completed. Refresh the TDSS run page.",
  "updated_utc": "{utc_now()}"
}}
EOF
if [ "$EASYWAVE_STATUS" -ne 0 ]; then
  echo "[TDSS {TDSS_VERSION}] EasyWave exited with status $EASYWAVE_STATUS; products were still collected from available outputs." | tee -a "$RUN_DIR/tdss_wsl_run.log"
fi
echo "[TDSS {TDSS_VERSION}] Complete" | tee -a "$RUN_DIR/tdss_wsl_run.log"
"""
    (run_dir / "run_in_wsl.sh").write_text(script)
    os.chmod(run_dir / "run_in_wsl.sh", 0o755)
    instructions = (
        "Run this from WSL:\n\n"
        f"cd {paths['project_root_wsl']}\n"
        f"bash runs/{run_dir.name}/run_in_wsl.sh\n\n"
        "Then refresh the TDSS run page. If your TDSS folder name changes, update config/tdss_config.json.\n"
    )
    (run_dir / "README.txt").write_text(instructions)


def make_bat_runner(run_dir: Path, cfg: dict) -> None:
    project_root = str(cfg_value(cfg, "project_root_wsl", DEFAULT_PROJECT_ROOT_WSL))
    bat = f"""@echo off
REM Fiji NTWC TDSS {TDSS_VERSION} Windows launcher
wsl bash {project_root}/runs/{run_dir.name}/run_in_wsl.sh
pause
"""
    (run_dir / "run_from_windows.bat").write_text(bat)


def make_initial_outputs(run_dir: Path, scenario: dict) -> None:
    (run_dir / "tdss_run.log").write_text(
        f"TDSS {TDSS_VERSION} run created at {utc_now()}\n"
        "Run status is tracked from WSL-generated files and EasyWave outputs.\n"
    )
    (run_dir / "bulletin_draft.txt").write_text(
        "FIJI NTWC DRAFT BULLETIN\n"
        f"Scenario: {scenario['name']}\n"
        f"Source: {scenario.get('source_type', 'okada')}, Mw {scenario['mw']}, lat {scenario['lat']}, lon {scenario['model_lon']}.\n"
        "This is a model scenario product. Review EasyWave outputs and duty officer procedures before operational use.\n"
    )
    _build_warning_bulletin(run_dir)


def create_run_folder(scenario: dict, pois: str) -> str:
    cfg = read_config()
    safe_name = safe_slug(scenario["name"], "scenario")
    safe_type = safe_slug(scenario.get("source_type", "source"), "source", 32)
    rid_base = f"{now_id()}_{safe_name}_{safe_type}"
    rid = rid_base
    run_dir = RUNS_DIR / rid
    if run_dir.exists():
        rid = f"{rid_base}_{uuid.uuid4().hex[:6]}"
        run_dir = RUNS_DIR / rid
    run_dir.mkdir(parents=True)

    paths = project_paths(cfg, scenario, rid)
    scenario.update({
        "created_utc": utc_now(),
        "tdss_version": TDSS_VERSION,
        "model_lon": normalize_lon(float(scenario["lon"])),
        "easywave_executable_wsl": paths["easywave_executable_wsl"],
        "grid_wsl": paths["propagation_grid_wsl"],
        "propagation_grid_wsl": paths["propagation_grid_wsl"],
        "inundation_grid_wsl": paths["inundation_grid_wsl"],
        "nested_enabled": paths["nested_enabled"],
        "nesting_profile": paths["nesting_profile"],
        "nesting_profile_name": paths["nesting_profile_name"],
        "propagation_region": paths["propagation_region"],
        "propagation_region_metadata": paths["propagation_region_metadata"],
        "inundation_region": paths["inundation_region"],
        "inundation_region_metadata": paths["inundation_region_metadata"],
        "logo_wsl": paths["logo_wsl"],
        "run_folder_wsl": paths["run_folder_wsl"],
        "run_folder_container": str(run_dir),
    })
    write_json(run_dir / "scenario.json", scenario)
    (run_dir / "scenario.poi").write_text(pois.strip() + "\n")
    make_wsl_runner(run_dir, scenario, cfg)
    make_bat_runner(run_dir, cfg)
    make_initial_outputs(run_dir, scenario)
    write_status(run_dir, "wsl_script_ready", "Scenario created. Execute run_in_wsl.sh from WSL to start EasyWave.", "script_ready")
    return rid


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    cfg = read_config()
    runs = list_runs()
    return templates.TemplateResponse("dashboard.html", {"request": request, "cfg": cfg, "runs": runs, "tdss_version": TDSS_VERSION})


@app.get("/new", response_class=HTMLResponse)
def new_run(request: Request, preset: Optional[int] = None, kind: str = "earthquake"):
    cfg = read_config()
    source = None
    catalog = HISTORICAL_SCENARIOS if kind == "historical" else VOLCANO_SCENARIOS if kind == "volcano" else HISTORICAL_SCENARIOS
    if preset is not None and 0 <= preset < len(catalog):
        source = catalog[preset]
    profiles = nesting_profiles(cfg)
    default_profile = get_nesting_profile(cfg)
    return templates.TemplateResponse("new_run.html", {
        "request": request,
        "cfg": cfg,
        "pois": DEFAULT_POIS,
        "source": source,
        "kind": kind,
        "nesting_profiles": profiles,
        "default_nesting_profile": default_profile,
    })


@app.get("/scenarios", response_class=HTMLResponse)
def scenarios(request: Request):
    return templates.TemplateResponse("scenarios.html", {"request": request, "historical": HISTORICAL_SCENARIOS, "volcanoes": VOLCANO_SCENARIOS})


@app.get("/runs", response_class=HTMLResponse)
def runs_page(request: Request):
    return templates.TemplateResponse("runs.html", {"request": request, "runs": list_runs()})


@app.post("/runs")
def create_run(
    name: str = Form("manual_okada_test"), source_type: str = Form("earthquake"),
    lat: float = Form(...), lon: float = Form(...), mw: float = Form(...), depth_km: float = Form(12),
    strike: float = Form(205), dip: float = Form(45), rake: float = Form(90),
    length_km: float = Form(305), width_km: float = Form(101), slip_m: float = Form(4.47),
    nesting_profile: str = Form(""), propagation_region: str = Form(""), inundation_region: str = Form(""),
    grid_wsl: str = Form(""), duration_min: int = Form(180), progress_min: int = Form(10), propagation_min: int = Form(5),
    nested_enabled: Optional[str] = Form("on"), inundation_grid_wsl: str = Form(""),
    inundation_duration_min: int = Form(60), inundation_progress_min: int = Form(5), inundation_propagation_min: int = Form(5),
    pois: str = Form(DEFAULT_POIS), no_video: Optional[str] = Form("on"), mechanism: str = Form("reverse"),
):
    cfg = read_config()
    selected_profile_id = nesting_profile.strip() or str(cfg_value(cfg, "default_nesting_profile", SUVA_NESTING_PROFILE_ID))
    selected_profile = get_nesting_profile(cfg, selected_profile_id)
    selected_propagation_region = propagation_region.strip() or str(
        cfg_value(cfg, "default_propagation_region", selected_profile.get("active_propagation_region", "R1"))
    )
    selected_inundation_region = inundation_region.strip() or str(
        cfg_value(cfg, "default_inundation_region", selected_profile.get("active_inundation_region", "R4"))
    )
    profile_propagation_grid = region_grid_path(get_nesting_region(selected_profile, selected_propagation_region, "propagation"))
    profile_inundation_grid = region_grid_path(get_nesting_region(selected_profile, selected_inundation_region, "inundation"))
    propagation_grid = grid_wsl.strip() or profile_propagation_grid or str(cfg_value(cfg, "default_propagation_grid_wsl", cfg_value(cfg, "default_grid_wsl", DEFAULT_GRID)))
    inundation_grid = inundation_grid_wsl.strip() or profile_inundation_grid or str(cfg_value(cfg, "default_inundation_grid_wsl", DEFAULT_INUNDATION_GRID))
    scenario = {
        "name": name,
        "source_type": source_type,
        "lat": lat,
        "lon": lon,
        "model_lon": normalize_lon(lon),
        "mw": mw,
        "depth_km": depth_km,
        "strike": strike,
        "dip": dip,
        "rake": rake,
        "length_km": length_km,
        "width_km": width_km,
        "slip_m": slip_m,
        "mechanism": mechanism,
        "nesting_profile": selected_profile.get("id", selected_profile_id),
        "propagation_region": selected_propagation_region,
        "inundation_region": selected_inundation_region,
        "grid_wsl": propagation_grid,
        "propagation_grid_wsl": propagation_grid,
        "duration_min": duration_min,
        "progress_min": progress_min,
        "propagation_min": propagation_min,
        "nested_enabled": as_bool(nested_enabled, as_bool(cfg.get("default_nested_enabled"), True)),
        "inundation_grid_wsl": inundation_grid,
        "inundation_duration_min": inundation_duration_min,
        "inundation_progress_min": inundation_progress_min,
        "inundation_propagation_min": inundation_propagation_min,
        "no_video": as_bool(no_video),
    }
    rid = create_run_folder(scenario, pois)
    return RedirectResponse(f"/runs/{rid}", status_code=303)


@app.get("/runs/{run_id}", response_class=HTMLResponse)
def run_detail(request: Request, run_id: str):
    run_dir = RUNS_DIR / run_id
    if not run_dir.exists():
        return PlainTextResponse("Run not found", status_code=404)
    status = infer_run_status(run_dir)
    scenario = read_json(run_dir / "scenario.json", {})
    files = [{"name": f.name, "size": f.stat().st_size} for f in sorted(run_dir.iterdir()) if f.is_file()]
    logs = {}
    for name in ["tdss_wsl_run.log", "easywave_run.log", "easywave.log", "tdss_run.log"]:
        path = run_dir / name
        if path.exists():
            logs[name] = path.read_text(errors="ignore")[-4000:]
    return templates.TemplateResponse("run_detail.html", {
        "request": request,
        "run_id": run_id,
        "status": status,
        "scenario": scenario,
        "files": files,
        "products": classify_products(run_dir),
        "quality": product_quality(run_dir),
        "cfg": read_config(),
        "logs": logs,
    })


@app.get("/runs/{run_id}/files/{filename}")
def get_file(run_id: str, filename: str):
    path = RUNS_DIR / run_id / filename
    if not path.exists() or not path.is_file():
        return PlainTextResponse("File not found", status_code=404)
    return FileResponse(path)


@app.get("/settings", response_class=HTMLResponse)
def settings(request: Request):
    return templates.TemplateResponse("settings.html", {"request": request, "cfg": read_config(), "config_path": str(CONFIG_PATH)})


@app.get("/products", response_class=HTMLResponse)
def products(request: Request):
    return templates.TemplateResponse("products.html", {"request": request, "runs": list_runs()})


def run_payload(run_id: str) -> dict | None:
    run_dir = RUNS_DIR / run_id
    if not run_dir.exists():
        return None
    files = [{"name": f.name, "size": f.stat().st_size} for f in sorted(run_dir.iterdir()) if f.is_file()]
    return {
        "id": run_id,
        "scenario": read_json(run_dir / "scenario.json", {}),
        "status": infer_run_status(run_dir),
        "products": classify_products(run_dir),
        "quality": product_quality(run_dir),
        "files": files,
    }


@app.get("/api/runs")
def api_runs():
    return {"runs": list_runs()}


@app.get("/api/runs/{run_id}")
def api_run(run_id: str):
    payload = run_payload(run_id)
    if payload is None:
        return {"error": "run not found"}
    return payload


def build_health() -> dict:
    cfg = read_config()
    port = int(cfg.get("tdss_port") or 8148)
    paths = project_paths(cfg)
    profiles = nesting_profiles(cfg)
    external_assets = cfg.get("external_assets") or {}
    return {
        "status": "online",
        "service": "fj-tdss-m8",
        "tdss_version": TDSS_VERSION,
        "port": port,
        "gaps_safe": port != 8080,
        "gaps_warning": "Keep GAPS/SeisComP on 8080; TDSS M8 uses 8148.",
        "runs": len(list_runs()),
        "runs_dir": str(RUNS_DIR),
        "runs_dir_exists": RUNS_DIR.exists(),
        "runs_dir_writable": os.access(RUNS_DIR, os.W_OK),
        "config_path": str(CONFIG_PATH),
        "project_root_wsl": paths["project_root_wsl"],
        "easywave_path": paths["easywave_executable_wsl"],
        "grid_wsl": paths["propagation_grid_wsl"],
        "propagation_grid_wsl": paths["propagation_grid_wsl"],
        "inundation_grid_wsl": paths["inundation_grid_wsl"],
        "nested_enabled": paths["nested_enabled"],
        "nesting_profile": paths["nesting_profile"],
        "nesting_profile_name": paths["nesting_profile_name"],
        "propagation_region": paths["propagation_region"],
        "propagation_region_metadata": paths["propagation_region_metadata"],
        "inundation_region": paths["inundation_region"],
        "inundation_region_metadata": paths["inundation_region_metadata"],
        "nesting_profiles": profiles,
        "suva_nesting_regions": SUVA_NESTING_REGIONS,
        "external_assets": external_assets,
        "logo_wsl": paths["logo_wsl"],
        "port_plan": {"gaps_seiscomp": 8080, "tdss_m8": 8148},
    }


@app.get("/health", response_class=HTMLResponse)
def health_page(request: Request):
    return templates.TemplateResponse("health.html", {"request": request, "health": build_health(), "cfg": read_config()})


@app.get("/api/health")
def api_health():
    return build_health()


@app.get("/api/nesting/profiles")
def api_nesting_profiles():
    cfg = read_config()
    return {
        "default_nesting_profile": str(cfg_value(cfg, "default_nesting_profile", SUVA_NESTING_PROFILE_ID)),
        "profiles": nesting_profiles(cfg),
    }


@app.get("/seiscomp", response_class=HTMLResponse)
def seiscomp_import_page(request: Request):
    return templates.TemplateResponse("seiscomp.html", {"request": request, "sample_events": SEISCOMP_SAMPLE_EVENTS})


def scenario_from_seiscomp_event(event: dict, duration_min: int = 180) -> dict:
    cfg = read_config()
    profile_id = str(cfg_value(cfg, "default_nesting_profile", SUVA_NESTING_PROFILE_ID))
    profile = get_nesting_profile(cfg, profile_id)
    propagation_region = str(cfg_value(cfg, "default_propagation_region", profile.get("active_propagation_region", "R1")))
    inundation_region = str(cfg_value(cfg, "default_inundation_region", profile.get("active_inundation_region", "R4")))
    propagation_grid = (
        region_grid_path(get_nesting_region(profile, propagation_region, "propagation"))
        or str(cfg_value(cfg, "default_propagation_grid_wsl", cfg_value(cfg, "default_grid_wsl", DEFAULT_GRID)))
    )
    inundation_grid = (
        region_grid_path(get_nesting_region(profile, inundation_region, "inundation"))
        or str(cfg_value(cfg, "default_inundation_grid_wsl", DEFAULT_INUNDATION_GRID))
    )
    return {
        "name": f"seiscomp_{event.get('event_id', 'event')}",
        "source_type": "earthquake",
        "lat": float(event["lat"]),
        "lon": float(event["lon"]),
        "model_lon": normalize_lon(float(event["lon"])),
        "mw": float(event["mw"]),
        "depth_km": float(event.get("depth_km", 12)),
        "strike": float(event.get("strike", 205)),
        "dip": float(event.get("dip", 45)),
        "rake": float(event.get("rake", 90)),
        "length_km": float(event.get("length_km", max(80, float(event["mw"]) * 25))),
        "width_km": float(event.get("width_km", max(35, float(event["mw"]) * 9))),
        "slip_m": float(event.get("slip_m", max(1.0, (float(event["mw"]) - 6.5) * 1.5))),
        "mechanism": event.get("mechanism", "reverse"),
        "nesting_profile": profile.get("id", profile_id),
        "propagation_region": propagation_region,
        "inundation_region": inundation_region,
        "grid_wsl": propagation_grid,
        "propagation_grid_wsl": propagation_grid,
        "nested_enabled": as_bool(cfg.get("default_nested_enabled"), True),
        "inundation_grid_wsl": inundation_grid,
        "inundation_duration_min": int(cfg_value(cfg, "default_inundation_duration_min", 60)),
        "inundation_progress_min": int(cfg_value(cfg, "default_inundation_progress_min", 5)),
        "inundation_propagation_min": int(cfg_value(cfg, "default_inundation_propagation_min", 5)),
        "duration_min": int(duration_min),
        "progress_min": 10,
        "propagation_min": 5,
        "no_video": True,
        "seiscomp_event_id": event.get("event_id", ""),
    }


@app.post("/seiscomp/import")
def import_seiscomp_event(
    event_id: str = Form("manual_event"), mw: float = Form(...), lat: float = Form(...), lon: float = Form(...), depth_km: float = Form(12),
    strike: float = Form(205), dip: float = Form(45), rake: float = Form(90), duration_min: int = Form(180),
):
    event = {"event_id": event_id, "mw": mw, "lat": lat, "lon": lon, "depth_km": depth_km, "strike": strike, "dip": dip, "rake": rake}
    scenario = scenario_from_seiscomp_event(event, duration_min=duration_min)
    rid = create_run_folder(scenario, DEFAULT_POIS)
    return RedirectResponse(f"/runs/{rid}", status_code=303)


@app.get("/seiscomp/sample/{idx}")
def import_sample_seiscomp(idx: int):
    if idx < 0 or idx >= len(SEISCOMP_SAMPLE_EVENTS):
        return PlainTextResponse("Sample event not found", status_code=404)
    scenario = scenario_from_seiscomp_event(SEISCOMP_SAMPLE_EVENTS[idx], duration_min=180)
    rid = create_run_folder(scenario, DEFAULT_POIS)
    return RedirectResponse(f"/runs/{rid}", status_code=303)


def build_summary_products_for_run(run_dir: Path) -> list[str]:
    scenario = read_json(run_dir / "scenario.json", {})
    status = infer_run_status(run_dir)
    products = classify_products(run_dir)
    created = []
    lines = [
        "FIJI NTWC TDSS MODEL SUMMARY",
        f"Generated UTC: {utc_now()}",
        f"Run: {run_dir.name}",
        f"Scenario: {scenario.get('name', '')}",
        f"Source type: {scenario.get('source_type', '')}",
        f"Mw: {scenario.get('mw', '')}  Lat: {scenario.get('lat', '')}  Lon: {scenario.get('model_lon', scenario.get('lon', ''))}  Depth km: {scenario.get('depth_km', '')}",
        f"Strike/Dip/Rake: {scenario.get('strike', '')}/{scenario.get('dip', '')}/{scenario.get('rake', '')}",
        f"Status: {status.get('status', '')}",
        f"Progress: {status.get('progress', {}).get('percent', 0)}%",
        "",
        "Product readiness:",
    ]
    for key, ready in products.items():
        lines.append(f"- {key}: {'READY' if ready else 'WAITING'}")
    lines.append("")
    if (run_dir / "eWave.poi.summary").exists():
        lines.append("POI summary excerpt:")
        lines.append((run_dir / "eWave.poi.summary").read_text(errors="ignore")[:4000])
    else:
        lines.append("POI summary not available yet. Run EasyWave first.")
    (run_dir / "tdss_operational_summary.txt").write_text("\n".join(lines) + "\n")
    created.append("tdss_operational_summary.txt")
    created.extend(_build_warning_bulletin(run_dir))

    csv_lines = ["product,ready,file"]
    product_files = {
        "scenario_json": "scenario.json",
        "scenario_poi": "scenario.poi",
        "okada_initial_surface": "okada_initial_surface.grd",
        "max_wave_grid": "eWave.2D.sshmax",
        "poi_summary": "eWave.poi.summary",
        "simulation_video": "simulation.mp4",
        "bulletin_draft": "bulletin_draft.txt",
        "warning_bulletin_txt": "warning_bulletin.txt",
        "warning_bulletin_html": "warning_bulletin.html",
        "run_log": "tdss_wsl_run.log",
    }
    for label, filename in product_files.items():
        csv_lines.append(f"{label},{'yes' if (run_dir / filename).exists() else 'no'},{filename}")
    (run_dir / "product_manifest.csv").write_text("\n".join(csv_lines) + "\n")
    created.append("product_manifest.csv")

    if not (run_dir / "duty_officer_notes.txt").exists():
        (run_dir / "duty_officer_notes.txt").write_text(
            "Duty Officer review notes\n"
            "1. Confirm event parameters and mechanism.\n"
            "2. Confirm grid coverage and omitted POIs.\n"
            "3. Review ETA and max wave outputs.\n"
            "4. Compare with tide gauges and official SOP thresholds.\n"
            "5. Prepare/approve bulletin if required.\n"
        )
        created.append("duty_officer_notes.txt")
    return created


@app.get("/runs/{run_id}/build-products")
def build_products(run_id: str):
    run_dir = RUNS_DIR / run_id
    if not run_dir.exists():
        return PlainTextResponse("Run not found", status_code=404)
    build_summary_products_for_run(run_dir)
    return RedirectResponse(f"/runs/{run_id}", status_code=303)


@app.get("/runs/{run_id}/logs", response_class=HTMLResponse)
def run_logs(request: Request, run_id: str):
    run_dir = RUNS_DIR / run_id
    if not run_dir.exists():
        return PlainTextResponse("Run not found", status_code=404)
    wanted = ["tdss_wsl_run.log", "easywave_run.log", "easywave.log", "tdss_run.log", "AUTO_RUN_FROM_FORM.log"]
    logs = {}
    for name in wanted:
        path = run_dir / name
        if path.exists():
            logs[name] = path.read_text(errors="ignore")[-12000:]
    return templates.TemplateResponse("logs.html", {"request": request, "run_id": run_id, "logs": logs})


@app.get("/map", response_class=HTMLResponse)
def map_preview(request: Request, run_id: Optional[str] = None):
    scenario = None
    if run_id:
        run_dir = RUNS_DIR / run_id
        if run_dir.exists():
            scenario = read_json(run_dir / "scenario.json", {})
    return templates.TemplateResponse("map.html", {
        "request": request,
        "run_id": run_id,
        "scenario": scenario,
        "pois": MAP_POIS,
        "volcanoes": MAP_VOLCANOES,
        "stations": MAP_STATIONS,
        "sources": MAP_SOURCES,
        "cfg": read_config(),
    })


@app.get("/api/map/layers")
def api_map_layers():
    return {
        "pois": MAP_POIS,
        "volcanoes": MAP_VOLCANOES,
        "stations": MAP_STATIONS,
        "sources": MAP_SOURCES,
        "geojson": build_map_geojson(),
        "projection": {
            "crs": "EPSG:4326",
            "model_lon_range": [-180, 180],
            "display_lon_range": [160, 200],
            "note": "Longitudes west of the dateline are shifted east for display only.",
        },
    }


@app.get("/api/map/geojson")
def api_map_geojson():
    return build_map_geojson()


@app.get("/api/runs/{run_id}/progress")
def api_run_progress(run_id: str):
    payload = run_payload(run_id)
    if payload is None:
        return {"error": "run not found"}
    return payload["status"]
