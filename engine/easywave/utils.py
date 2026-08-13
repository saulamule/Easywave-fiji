#!/usr/bin/env python3
"""Shared utilities for the EasyWave SATREPS workflow.

Centralises functions that were previously duplicated between
run_volcano_tsunami.py and scenario_form_server.py.
"""

from __future__ import annotations

import csv
from pathlib import Path


def optional_float(value: str | None) -> float | None:
    """Return a float or None for blank / ND / N/A values."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() in {"ND", "N/A", "NA"}:
        return None
    return float(text)


def load_volcano_catalog(path: Path) -> list[dict[str, object]]:
    """Load the SATREPS/SATREPS-course volcano CSV.

    Returns an empty list (rather than raising) when *path* does not exist,
    so the browser form can still open without the course data mounted.
    Raises FileNotFoundError only when the caller explicitly needs the catalog
    (e.g. --volcano-name was passed on the CLI).
    """
    if not path.exists():
        return []
    records: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                # Supports both the original SATREPS-course CSV headers and
                # the simplified package catalog headers.
                lat = optional_float(row.get("Latitude") or row.get("lat"))
                lon = optional_float(row.get("Longitude") or row.get("lon"))
                if lat is None or lon is None:
                    continue
                records.append({
                    "number": (row.get("NUMBER") or row.get("number") or "").strip(),
                    "name": (row.get("NAME") or row.get("name") or "").strip(),
                    "lat": lat,
                    "lon": lon,
                    "lon_0360": optional_float(row.get("Longitude (0-360)") or row.get("lon_0360")),
                    "type": (row.get("TYPE (Modified)") or row.get("type") or "").strip(),
                    "location": (row.get("LOCATION") or row.get("location") or "").strip(),
                    "azimuth_deg": optional_float(row.get("Projectedangle") or row.get("azimuth_deg")),
                    "basal_width_km": optional_float(row.get("Basal Width (km)") or row.get("basal_width_km")),
                    "volume_km3": optional_float(row.get("Volume (km3)") or row.get("volume_km3")),
                })
            except ValueError:
                continue
    return records


def find_volcano(catalog: list[dict[str, object]], query: str) -> dict[str, object]:
    """Find a unique volcano by name or catalog number (case-insensitive)."""
    needle = query.strip().lower()
    if not needle:
        raise ValueError("Volcano name/number is empty")
    for record in catalog:
        if needle in {str(record["number"]).lower(), str(record["name"]).lower()}:
            return record
    matches = [
        record for record in catalog
        if needle in str(record["name"]).lower() or needle in str(record["number"]).lower()
    ]
    if not matches:
        raise ValueError(f"No volcano catalog match for {query!r}")
    if len(matches) > 1:
        labels = ", ".join(f"{m['number']} {m['name']}" for m in matches[:8])
        raise ValueError(f"Multiple volcano catalog matches for {query!r}: {labels}")
    return matches[0]
