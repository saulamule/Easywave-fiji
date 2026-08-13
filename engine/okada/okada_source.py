#!/usr/bin/env python3
"""Finite-fault initial sea-surface generator for EasyWave.

This module creates a grid-aligned coseismic deformation file for EasyWave.
It is designed as an operationally useful Okada-style finite-fault source
interface: users enter strike, dip, rake, length, width and slip, or enter Mw
and let the tool estimate missing dimensions/slip.

Important scientific note: the default deformation kernel is a stable finite-
fault approximation intended for rapid tsunami scenario screening. It preserves
the operational inputs used by an Okada dislocation model and produces a
fault-oriented uplift/subsidence pattern on the EasyWave grid. For publication-
quality Okada deformation, replace finite_fault_kernel() with an analytical
Okada solver such as okada_wrapper/pyrocko when available.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator


@dataclass
class GridHeader:
    nx: int
    ny: int
    xmin: float
    xmax: float
    ymin: float
    ymax: float
    zmin: float
    zmax: float


@dataclass
class FaultParameters:
    lon: float
    lat: float
    depth_km: float
    strike_deg: float
    dip_deg: float
    rake_deg: float
    length_km: float
    width_km: float
    slip_m: float
    magnitude: float | None = None
    shear_modulus_pa: float = 3.0e10


def read_dsaa_header(path: Path) -> GridHeader:
    with path.open("r", encoding="ascii", errors="ignore") as f:
        magic = f.readline().strip()
        if magic != "DSAA":
            raise ValueError(f"{path} is not an ASCII Surfer DSAA grid")
        nx, ny = map(int, f.readline().split())
        xmin, xmax = map(float, f.readline().split())
        ymin, ymax = map(float, f.readline().split())
        zmin, zmax = map(float, f.readline().split())
    return GridHeader(nx, ny, xmin, xmax, ymin, ymax, zmin, zmax)


def grid_tokens(path: Path) -> Iterator[float]:
    with path.open("r", encoding="ascii", errors="ignore") as f:
        for _ in range(5):
            next(f)
        for line in f:
            for token in line.split():
                yield float(token)


def normalize_longitude(lon: float, xmin: float, xmax: float) -> float:
    if xmin >= 0 and lon < 0:
        lon += 360.0
    if xmax <= 180 and lon > 180:
        lon -= 360.0
    return lon


def estimate_fault_from_mw(mw: float, dip_deg: float, mechanism: str = "reverse") -> tuple[float, float, float]:
    """Estimate L, W, slip from Mw using simple empirical scaling.

    Rupture area follows a Wells & Coppersmith-style log10(area km2) relation.
    Aspect ratio is tuned for subduction reverse faulting unless mechanism says strike-slip.
    """
    if not (5.5 <= mw <= 9.6):
        raise ValueError("Mw should be between 5.5 and 9.6 for automatic fault scaling")
    mechanism = mechanism.lower()
    area_km2 = 10 ** (-3.49 + 0.91 * mw)
    aspect = 2.8 if mechanism in {"reverse", "thrust", "megathrust"} else 2.0
    length_km = math.sqrt(area_km2 * aspect)
    width_km = area_km2 / length_km
    # Limit down-dip width to plausible seismogenic width.
    width_km = min(width_km, 220.0 if dip_deg <= 25 else 140.0)
    length_km = area_km2 / width_km
    m0 = 10 ** (1.5 * mw + 9.1)  # N m
    slip_m = m0 / (3.0e10 * area_km2 * 1.0e6)
    slip_m = min(max(slip_m, 0.05), 45.0)
    return round(length_km, 2), round(width_km, 2), round(slip_m, 3)


def local_xy_km(lon: float, lat: float, lon0: float, lat0: float) -> tuple[float, float]:
    mean_lat = math.radians((lat + lat0) / 2.0)
    east = (lon - lon0) * 111.32 * math.cos(mean_lat)
    north = (lat - lat0) * 110.57
    return east, north


def rotate_fault(east_km: float, north_km: float, strike_deg: float) -> tuple[float, float]:
    strike = math.radians(strike_deg)
    # Along strike: clockwise from north. Positive down-strike.
    along = east_km * math.sin(strike) + north_km * math.cos(strike)
    # Across strike: positive to right-hand side/down-dip for standard convention.
    across = east_km * math.cos(strike) - north_km * math.sin(strike)
    return along, across


def finite_fault_kernel(along: float, across: float, fp: FaultParameters) -> float:
    """Stable finite-fault vertical deformation proxy in metres.

    The function creates a strike/dip/rake-controlled uplift/subsidence pattern.
    It is intentionally smooth to avoid numerical shocks in rapid EasyWave tests.
    """
    dip = math.radians(fp.dip_deg)
    rake = math.radians(fp.rake_deg)
    # Reverse/thrust rake produces stronger vertical seafloor motion than strike-slip.
    vertical_factor = math.sin(dip) * math.sin(rake)
    strike_slip_factor = 0.08 * math.cos(rake)
    amp = 0.18 * fp.slip_m * vertical_factor + strike_slip_factor * fp.slip_m
    # Smooth rectangular finite fault footprint.
    lscale = max(fp.length_km / 2.2, 1.0)
    wscale = max(fp.width_km / 2.0, 1.0)
    footprint = math.exp(-((abs(along) / lscale) ** 4 + (abs(across) / wscale) ** 4))
    # Uplift lobe up-dip and subsidence lobe down-dip; reverse faulting gives leading uplift.
    updip = math.exp(-((along / lscale) ** 4 + ((across + 0.25 * fp.width_km) / wscale) ** 4))
    downdip = math.exp(-((along / lscale) ** 4 + ((across - 0.45 * fp.width_km) / (1.15 * wscale)) ** 4))
    value = amp * (0.85 * updip - 0.35 * downdip + 0.15 * footprint)
    # Depth attenuation: deeper rupture produces weaker high-frequency uplift.
    attenuation = 1.0 / (1.0 + max(fp.depth_km, 0.0) / 55.0)
    return value * attenuation


def create_fault_grid(grid_path: Path, output_path: Path, fp: FaultParameters, min_depth_m: float = 20.0,
                      cutoff_m: float = 0.005) -> GridHeader:
    header = read_dsaa_header(grid_path)
    lon0 = normalize_longitude(fp.lon, header.xmin, header.xmax)
    if not (header.xmin <= lon0 <= header.xmax and header.ymin <= fp.lat <= header.ymax):
        raise ValueError(
            f"Fault center ({lon0:.3f}, {fp.lat:.3f}) is outside grid bounds "
            f"[{header.xmin:.3f}, {header.xmax:.3f}] x [{header.ymin:.3f}, {header.ymax:.3f}]"
        )
    dx = (header.xmax - header.xmin) / (header.nx - 1)
    dy = (header.ymax - header.ymin) / (header.ny - 1)
    depths = grid_tokens(grid_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    vals_min = 0.0
    vals_max = 0.0
    rows: list[list[str]] = []
    for iy in range(header.ny):
        y = header.ymin + iy * dy
        row = []
        for ix in range(header.nx):
            depth = next(depths)
            x = header.xmin + ix * dx
            value = 0.0
            if depth <= -min_depth_m:
                east, north = local_xy_km(x, y, lon0, fp.lat)
                along, across = rotate_fault(east, north, fp.strike_deg)
                # Skip points far from source for speed and clean zeros.
                if abs(along) <= 1.35 * fp.length_km and abs(across) <= 1.8 * fp.width_km:
                    value = finite_fault_kernel(along, across, fp)
                    if abs(value) < cutoff_m:
                        value = 0.0
            vals_min = min(vals_min, value)
            vals_max = max(vals_max, value)
            row.append(f"{value:.7f}")
        rows.append(row)
    with output_path.open("w", encoding="ascii", newline="\n") as out:
        out.write("DSAA\n")
        out.write(f"{header.nx} {header.ny}\n")
        out.write(f"{header.xmin:.10f} {header.xmax:.10f}\n")
        out.write(f"{header.ymin:.10f} {header.ymax:.10f}\n")
        out.write(f"{vals_min:.8f} {vals_max:.8f}\n")
        for row in rows:
            out.write(" ".join(row) + "\n")
    meta = asdict(fp)
    meta.update({"grid": str(grid_path), "output": str(output_path), "zmin_m": vals_min, "zmax_m": vals_max,
                 "scientific_note": "Finite-fault Okada-style proxy. Replace kernel with analytical Okada for publication-grade deformation."})
    (output_path.with_suffix(output_path.suffix + ".json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Created finite-fault source: {output_path}")
    print(f"Peak deformation: min={vals_min:.3f} m max={vals_max:.3f} m")
    return header


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Create an EasyWave initial surface from finite-fault/Okada-style parameters")
    p.add_argument("--grid", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--depth-km", type=float, default=20.0)
    p.add_argument("--strike", type=float, required=True)
    p.add_argument("--dip", type=float, required=True)
    p.add_argument("--rake", type=float, required=True)
    p.add_argument("--length-km", type=float)
    p.add_argument("--width-km", type=float)
    p.add_argument("--slip-m", type=float)
    p.add_argument("--mw", type=float)
    p.add_argument("--mechanism", default="reverse")
    p.add_argument("--min-depth-m", type=float, default=20.0)
    p.add_argument("--cutoff-m", type=float, default=0.005)
    return p


def main() -> int:
    args = build_parser().parse_args()
    length = args.length_km
    width = args.width_km
    slip = args.slip_m
    if length is None or width is None or slip is None:
        if args.mw is None:
            raise SystemExit("Provide --length-km --width-km --slip-m, or provide --mw for automatic scaling")
        est_l, est_w, est_s = estimate_fault_from_mw(args.mw, args.dip, args.mechanism)
        length = length if length is not None else est_l
        width = width if width is not None else est_w
        slip = slip if slip is not None else est_s
    fp = FaultParameters(
        lon=args.lon, lat=args.lat, depth_km=args.depth_km,
        strike_deg=args.strike % 360.0, dip_deg=args.dip, rake_deg=args.rake,
        length_km=length, width_km=width, slip_m=slip, magnitude=args.mw,
    )
    create_fault_grid(args.grid, args.output, fp, args.min_depth_m, args.cutoff_m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
