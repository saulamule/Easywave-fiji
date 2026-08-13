#!/usr/bin/env python3
"""Prepare, run, validate, and render an EasyWave volcanic-tsunami scenario.

This models a volcanic event as an instantaneous initial sea-surface displacement.
It does not model eruption, flank-collapse, or pyroclastic-flow dynamics directly.

Earthquake mode produces a simplified magnitude-based initial sea-surface proxy.
For scientific studies, replace it with a fault-dislocation source using strike,
dip, rake, slip, fault dimensions, and depth.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from utils import find_volcano, load_volcano_catalog, optional_float  # noqa: F401 shared helpers


ROOT = Path(__file__).resolve().parent

def load_package_config() -> dict:
    """Load optional package-level settings from config.json.

    This avoids hard-coded workstation paths. Values can also be overridden
    by environment variables or CLI arguments.
    """
    cfg_path = ROOT / "config.json"
    if not cfg_path.exists():
        return {}
    try:
        return json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Warning: could not read {cfg_path}: {exc}", file=sys.stderr)
        return {}

PACKAGE_CONFIG = load_package_config()
COURSE_VOLCANO_CSV = Path(
    os.environ.get(
        "SATREPS_VOLCANO_CSV",
        PACKAGE_CONFIG.get("volcano_catalog", str(ROOT / "catalogs" / "satreps_volcano_catalog.csv")),
    )
)


@dataclass(frozen=True)
class GridHeader:
    nx: int
    ny: int
    xmin: float
    xmax: float
    ymin: float
    ymax: float
    zmin: float
    zmax: float


# ---------------------------------------------------------------------------
# Source parameter estimation
# ---------------------------------------------------------------------------

def estimate_earthquake_proxy(magnitude: float) -> dict[str, float]:
    """Map Mw to conservative EasyWave initial-displacement proxy parameters.

    Returns a dict with keys: amplitude_m, inner_km, outer_km.
    This is intentionally simple — a real earthquake source should use a fault
    model with strike, dip, rake, slip, dimensions, and depth.
    """
    if not (5.0 <= magnitude <= 9.5):
        raise ValueError("Earthquake magnitude should be between Mw 5.0 and Mw 9.5")
    scale = 10 ** (0.5 * (magnitude - 7.0))
    amplitude = min(max(0.25 * 10 ** (magnitude - 7.0), 0.10), 3.0)
    inner = min(max(22.0 * scale, 18.0), 140.0)
    outer = min(max(inner * 2.8, 45.0), 360.0)
    return {
        "amplitude_m": round(amplitude, 3),
        "inner_km": round(inner, 1),
        "outer_km": round(outer, 1),
        "source_shape": "uplift",
    }


# ---------------------------------------------------------------------------
# Grid I/O
# ---------------------------------------------------------------------------

def read_dsaa_header(path: Path) -> GridHeader:
    with path.open("r", encoding="ascii", errors="strict") as handle:
        if handle.readline().strip() != "DSAA":
            raise ValueError(f"{path} is not a Surfer ASCII (DSAA) grid")
        nx, ny = map(int, handle.readline().split())
        xmin, xmax = map(float, handle.readline().split())
        ymin, ymax = map(float, handle.readline().split())
        zmin, zmax = map(float, handle.readline().split())
    return GridHeader(nx, ny, xmin, xmax, ymin, ymax, zmin, zmax)


def grid_tokens(path: Path):
    with path.open("r", encoding="ascii", errors="strict") as handle:
        for _ in range(5):
            next(handle)
        for line in handle:
            yield from (float(value) for value in line.split())


def normalize_longitude(lon: float, xmin: float, xmax: float) -> float:
    candidates = (lon, lon + 360.0, lon - 360.0)
    inside = [value for value in candidates if xmin <= value <= xmax]
    if inside:
        return inside[0]
    center = (xmin + xmax) / 2.0
    return min(candidates, key=lambda value: abs(value - center))


def read_pois(path: Path, header: GridHeader | None = None):
    pois = []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) < 3:
            raise ValueError(f"Invalid POI at {path}:{line_number}: {raw}")
        name, lon_text, lat_text = fields[:3]
        lon, lat = float(lon_text), float(lat_text)
        if header:
            lon = normalize_longitude(lon, header.xmin, header.xmax)
        pois.append((name, lon, lat))
    return pois


def write_normalized_pois(source: Path, target: Path, header: GridHeader) -> int:
    pois = read_pois(source, header)
    inside = [p for p in pois if header.xmin <= p[1] <= header.xmax and header.ymin <= p[2] <= header.ymax]
    outside = [p for p in pois if not (header.xmin <= p[1] <= header.xmax and header.ymin <= p[2] <= header.ymax)]
    omitted_path = target.parent / "poi_omitted_outside_grid.lst"
    if outside:
        omitted_path.write_text(
            "# POIs omitted because they fall outside the selected bathymetry grid\n"
            "# NAME NORMALIZED_LONGITUDE LATITUDE\n"
            + "".join(f"{name} {lon:.8f} {lat:.8f}\n" for name, lon, lat in outside),
            encoding="ascii",
        )
    elif omitted_path.exists():
        omitted_path.unlink()
    if not inside:
        raise ValueError(
            "No POIs fall inside the selected bathymetry grid. "
            f"Grid bounds are lon {header.xmin:.3f}..{header.xmax:.3f}, "
            f"lat {header.ymin:.3f}..{header.ymax:.3f}. "
            "For the SATREPS merged POIs, use a Vanuatu/Fiji/Tonga bathymetry grid. "
            f"See {omitted_path}."
        )
    target.write_text("".join(f"{name} {lon:.8f} {lat:.8f}\n" for name, lon, lat in inside), encoding="ascii")
    omitted = len(outside)
    if omitted:
        print(f"Warning: omitted {omitted} POI(s) outside the grid. See {omitted_path}")
    return len(inside)


def read_dsbb(path: Path):
    import numpy as np

    with path.open("rb") as handle:
        if handle.read(4) != b"DSBB":
            raise ValueError(f"{path} is not a Surfer binary (DSBB) grid")
        nx, ny = struct.unpack("<hh", handle.read(4))
        xmin, xmax, ymin, ymax, zmin, zmax = struct.unpack("<6d", handle.read(48))
        data = np.fromfile(handle, dtype="<f4", count=nx * ny)
    if data.size != nx * ny:
        raise ValueError(f"Truncated grid: {path}")
    return GridHeader(nx, ny, xmin, xmax, ymin, ymax, zmin, zmax), data.reshape(ny, nx)


# ---------------------------------------------------------------------------
# Source generation
# ---------------------------------------------------------------------------

def source_value(lon, lat, center_lon, center_lat, inner_km, outer_km, azimuth_deg):
    mean_lat = math.radians((lat + center_lat) / 2.0)
    east = (lon - center_lon) * 111.32 * math.cos(mean_lat)
    north = (lat - center_lat) * 110.57
    angle = math.radians(azimuth_deg)
    along = east * math.sin(angle) + north * math.cos(angle)
    across = east * math.cos(angle) - north * math.sin(angle)
    # Slight ellipticity represents an elongated caldera/collapse footprint.
    r2 = (along / 1.35) ** 2 + across**2
    inner = math.exp(-0.5 * r2 / (inner_km**2))
    outer = math.exp(-0.5 * r2 / (outer_km**2))
    balance = (inner_km / outer_km) ** 2
    return -inner + balance * outer


def uplift_source_value(lon, lat, center_lon, center_lat, radius_km, azimuth_deg):
    radius = source_radius_km(lon, lat, center_lon, center_lat, azimuth_deg)
    return math.exp(-0.5 * (radius / radius_km) ** 2)


def source_radius_km(lon, lat, center_lon, center_lat, azimuth_deg):
    mean_lat = math.radians((lat + center_lat) / 2.0)
    east = (lon - center_lon) * 111.32 * math.cos(mean_lat)
    north = (lat - center_lat) * 110.57
    angle = math.radians(azimuth_deg)
    along = east * math.sin(angle) + north * math.cos(angle)
    across = east * math.cos(angle) - north * math.sin(angle)
    return math.sqrt((along / 1.35) ** 2 + across**2)


def create_source_grid(grid_path: Path, output_path: Path, lon: float, lat: float,
                       amplitude_m: float, inner_km: float, outer_km: float,
                       azimuth_deg: float, min_depth_m: float,
                       relative_cutoff: float = 0.01,
                       source_shape: str = "uplift") -> GridHeader:
    header = read_dsaa_header(grid_path)
    lon = normalize_longitude(lon, header.xmin, header.xmax)
    if not (header.xmin <= lon <= header.xmax and header.ymin <= lat <= header.ymax):
        raise ValueError(
            f"Source ({lon:.3f}, {lat:.3f}) is outside grid bounds "
            f"[{header.xmin:.3f}, {header.xmax:.3f}] x [{header.ymin:.3f}, {header.ymax:.3f}]"
        )
    if not (0 < amplitude_m <= 10.0):
        raise ValueError("--amplitude-m must be greater than 0 and no more than 10 m")
    if not (0 < inner_km < outer_km):
        raise ValueError("Require 0 < --inner-km < --outer-km")
    if not (0 <= relative_cutoff < 1):
        raise ValueError("--relative-cutoff must be at least 0 and less than 1")
    if source_shape not in {"uplift", "balanced"}:
        raise ValueError("--source-shape must be uplift or balanced")

    dx = (header.xmax - header.xmin) / (header.nx - 1)
    dy = (header.ymax - header.ymin) / (header.ny - 1)
    if source_shape == "uplift":
        raw_at_center = uplift_source_value(lon, lat, lon, lat, inner_km, azimuth_deg)
    else:
        raw_at_center = source_value(lon, lat, lon, lat, inner_km, outer_km, azimuth_deg)
    scale = amplitude_m / abs(raw_at_center)
    depths = grid_tokens(grid_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="ascii", newline="\n") as out:
        out.write("DSAA\n")
        out.write(f"{header.nx} {header.ny}\n")
        out.write(f"{header.xmin:.10f} {header.xmax:.10f}\n")
        out.write(f"{header.ymin:.10f} {header.ymax:.10f}\n")
        out.write(f"{-amplitude_m:.8f} {amplitude_m:.8f}\n")
        for iy in range(header.ny):
            row = []
            y = header.ymin + iy * dy
            for ix in range(header.nx):
                depth = next(depths)
                x = header.xmin + ix * dx
                value = 0.0
                if depth <= -min_depth_m:
                    radius = source_radius_km(x, y, lon, lat, azimuth_deg)
                    support_km = inner_km if source_shape == "uplift" else outer_km
                    taper_start = 2.5 * support_km
                    taper_end = 3.0 * support_km
                    if radius < taper_end:
                        if source_shape == "uplift":
                            raw = uplift_source_value(x, y, lon, lat, inner_km, azimuth_deg)
                        else:
                            raw = source_value(x, y, lon, lat, inner_km, outer_km, azimuth_deg)
                        value = scale * raw
                        if radius > taper_start:
                            phase = (radius - taper_start) / (taper_end - taper_start)
                            value *= 0.5 * (1.0 + math.cos(math.pi * phase))
                    if abs(value) < amplitude_m * relative_cutoff:
                        value = 0.0
                row.append(f"{value:.7f}")
            out.write(" ".join(row) + "\n")

    print(f"Created source: {output_path}")
    print(
        f"Grid: {header.nx} x {header.ny}; source center: {lon:.5f}, {lat:.5f}; "
        f"shape: {source_shape}"
    )
    return header


# ---------------------------------------------------------------------------
# Output validation and rendering
# ---------------------------------------------------------------------------

def output_files(directory: Path):
    def seconds(path):
        match = re.search(r"\.(\d+)\.ssh$", path.name)
        return int(match.group(1)) if match else -1
    return sorted(directory.glob("eWave.2D.*.ssh"), key=seconds)


def validate_outputs(directory: Path, max_abs_m: float = 20.0):
    import numpy as np

    valid = []
    for path in output_files(directory):
        try:
            _, data = read_dsbb(path)
        except Exception as exc:
            print(f"Stopped at {path.name}: {exc}", file=sys.stderr)
            break
        if not np.isfinite(data).all():
            print(f"Stopped at {path.name}: NaN or infinity detected", file=sys.stderr)
            break
        peak = float(np.max(np.abs(data)))
        if peak > max_abs_m:
            print(f"Stopped at {path.name}: peak {peak:.3g} m exceeds {max_abs_m:g} m", file=sys.stderr)
            break
        valid.append(path)
    if not valid:
        raise RuntimeError("No finite, bounded EasyWave propagation grids were found")
    print(f"Validated {len(valid)} propagation frame(s)")
    return valid


def load_dsaa(path: Path, stride: int = 8):
    import numpy as np

    header = read_dsaa_header(path)
    values = np.fromiter(grid_tokens(path), dtype=float, count=header.nx * header.ny)
    values = values.reshape(header.ny, header.nx)
    return header, values[::stride, ::stride]


def render_video(directory: Path, bathymetry: Path, poi_path: Path, video: Path,
                 color_limit_m: float, fps: int, logo: Path | None, max_abs_m: float):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    frames = validate_outputs(directory, max_abs_m)
    bathy_header, bathy = load_dsaa(bathymetry)
    pois = read_pois(poi_path, bathy_header)
    frame_dir = directory / "video_frames"
    if frame_dir.exists():
        shutil.rmtree(frame_dir)
    frame_dir.mkdir(parents=True)

    land = np.ma.masked_where(bathy < 0, bathy)
    ocean = np.ma.masked_where(bathy >= 0, bathy)
    for index, path in enumerate(frames):
        wave_header, wave = read_dsbb(path)
        fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=120)
        ax.imshow(ocean, extent=(bathy_header.xmin, bathy_header.xmax, bathy_header.ymin, bathy_header.ymax),
                  origin="lower", cmap="Blues_r", alpha=0.48, aspect="auto")
        ax.imshow(land, extent=(bathy_header.xmin, bathy_header.xmax, bathy_header.ymin, bathy_header.ymax),
                  origin="lower", cmap="terrain", aspect="auto")
        masked = np.ma.masked_where(np.abs(wave) < color_limit_m / 100.0, wave)
        image = ax.imshow(masked, extent=(wave_header.xmin, wave_header.xmax, wave_header.ymin, wave_header.ymax),
                          origin="lower", cmap="seismic", vmin=-color_limit_m, vmax=color_limit_m,
                          alpha=0.78, aspect="auto")
        for name, lon, lat in pois:
            if bathy_header.xmin <= lon <= bathy_header.xmax and bathy_header.ymin <= lat <= bathy_header.ymax:
                ax.plot(lon, lat, "o", ms=3, color="#ffd43b", mec="black", mew=0.4)
                ax.text(lon, lat, " " + name, fontsize=5.5, color="black")
        seconds = int(re.search(r"\.(\d+)\.ssh$", path.name).group(1))
        ax.set_title(f"Volcanic Tsunami Scenario   {seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        fig.colorbar(image, ax=ax, label="Sea-surface displacement (m)", shrink=0.78)
        if logo and logo.exists():
            logo_image = plt.imread(logo)
            inset = fig.add_axes([0.015, 0.80, 0.12, 0.16])
            inset.imshow(logo_image)
            inset.axis("off")
        fig.tight_layout()
        fig.savefig(frame_dir / f"frame_{index:05d}.png", facecolor="white")
        plt.close(fig)

    preview_frame = frame_dir / "frame_00000.png"
    if preview_frame.exists():
        shutil.copyfile(preview_frame, directory / "map_preview.png")
    final_frame = frame_dir / f"frame_{len(frames) - 1:05d}.png"
    if final_frame.exists():
        shutil.copyfile(final_frame, directory / "max_wave_map.png")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found; PNG frames were created but MP4 encoding was skipped")
    video.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        ffmpeg, "-y", "-framerate", str(fps), "-i", str(frame_dir / "frame_%05d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(video)
    ], check=True)
    print(f"Created video: {video}")


# ---------------------------------------------------------------------------
# EasyWave invocation
# ---------------------------------------------------------------------------

def find_easywave(explicit: str | None) -> str:
    candidates = [explicit, os.environ.get("EASYWAVE_BIN"), "easywave", "ewStep"]
    for candidate in candidates:
        if not candidate:
            continue
        found = shutil.which(candidate)
        if found:
            return found
        if Path(candidate).is_file():
            return str(Path(candidate).resolve())
    raise FileNotFoundError("EasyWave executable not found. Pass --easywave /path/to/executable or set EASYWAVE_BIN")


def resolve_source_location(args) -> tuple[float, float, str]:
    volcano_name = getattr(args, "volcano_name", None)
    if volcano_name:
        catalog = load_volcano_catalog(args.volcano_csv)
        if not catalog:
            raise FileNotFoundError(f"Volcano catalog not found: {args.volcano_csv}")
        record = find_volcano(catalog, volcano_name)
        label = f"{record['number']} {record['name']} ({record['type']}, {record['location']})"
        print(f"Selected volcano catalog source: {label}")
        return float(record["lon"]), float(record["lat"]), label
    if args.source_lon is None or args.source_lat is None:
        raise ValueError("Provide --source-lon and --source-lat, or use --volcano-name with --volcano-csv")
    return float(args.source_lon), float(args.source_lat), "manual source"


# ---------------------------------------------------------------------------
# Subcommand implementations
# ---------------------------------------------------------------------------

def apply_config_json(args) -> None:
    """Overlay CLI args with scenario-level and package-level configuration.

    Precedence: explicit CLI argument > scenario_config.json > config.json > built-in defaults.
    """
    cfg = {}
    # Package defaults first.
    package_mapping = {
        "default_grid": "grid_path",
        "default_poi": "poi_path",
        "easywave_bin": "easywave_path",
        "logo_path": "logo_path",
        "volcano_catalog": "volcano_catalog",
    }
    for pkg_key, cfg_key in package_mapping.items():
        if pkg_key in PACKAGE_CONFIG and PACKAGE_CONFIG[pkg_key]:
            cfg[cfg_key] = PACKAGE_CONFIG[pkg_key]
    path = getattr(args, "config_json", None)
    if path:
        cfg.update(json.loads(Path(path).read_text(encoding="utf-8")))
    mapping = {
        "grid_path": "grid",
        "poi_path": "poi",
        "source_lon": "source_lon",
        "source_lat": "source_lat",
        "amplitude_m": "amplitude_m",
        "inner_km": "inner_km",
        "outer_km": "outer_km",
        "azimuth_deg": "azimuth_deg",
        "source_shape": "source_shape",
        "duration_min": "duration_min",
        "progress_min": "progress_min",
        "propagation_min": "propagation_min",
        "easywave_path": "easywave",
        "logo_path": "logo",
    }
    for cfg_key, arg_name in mapping.items():
        if cfg_key in cfg and getattr(args, arg_name, None) is None:
            value = cfg[cfg_key]
            if arg_name in ("grid", "poi", "logo") and value:
                value = Path(value)
            setattr(args, arg_name, value)
    # Source type: apply earthquake proxy if config says earthquake
    if cfg.get("source_type") == "earthquake" and cfg.get("magnitude"):
        try:
            proxy = estimate_earthquake_proxy(float(cfg["magnitude"]))
            for k, v in proxy.items():
                if getattr(args, k, None) is None:
                    setattr(args, k, v)
        except ValueError:
            pass


def prepare(args):
    apply_config_json(args)
    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    normalized_poi = run_dir / "fiji_tonga_normalized.poi"

    if getattr(args, "source_grid", None):
        source = args.source_grid.resolve()
        header = read_dsaa_header(source)
        print(f"Using externally generated source grid: {source}")
    else:
        source = run_dir / "volcano_initial_surface.grd"
        source_lon, source_lat, _ = resolve_source_location(args)
        header = create_source_grid(args.grid.resolve(), source, source_lon, source_lat,
                                    args.amplitude_m, args.inner_km, args.outer_km,
                                    args.azimuth_deg, args.min_depth_m, args.relative_cutoff,
                                    args.source_shape)
    count = write_normalized_pois(args.poi.resolve(), normalized_poi, header)
    print(f"Prepared {count} POI(s): {normalized_poi}")
    return source, normalized_poi


def run_model(args):
    apply_config_json(args)

    # Apply earthquake proxy parameters if requested
    if getattr(args, "earthquake_mw", None) is not None:
        proxy = estimate_earthquake_proxy(args.earthquake_mw)
        args.amplitude_m = args.amplitude_m or proxy["amplitude_m"]
        args.inner_km = args.inner_km or proxy["inner_km"]
        args.outer_km = args.outer_km or proxy["outer_km"]
        args.source_shape = args.source_shape or proxy["source_shape"]
        print(
            f"Earthquake Mw {args.earthquake_mw:.1f} proxy: "
            f"amplitude={args.amplitude_m} m, inner={args.inner_km} km, outer={args.outer_km} km"
        )

    source, poi = prepare(args)
    executable = find_easywave(args.easywave)
    command = [executable, "-grid", str(args.grid.resolve()), "-source", str(source),
               "-time", str(args.duration_min), "-progress", str(args.progress_min),
               "-propagation", str(args.propagation_min), "-poi", str(poi),
               "-poi_report"]
    print("Running:", " ".join(command))
    status = 0
    with (args.run_dir / "easywave_run.log").open("w", encoding="utf-8") as log:
        try:
            subprocess.run(command, cwd=args.run_dir, stdout=log, stderr=subprocess.STDOUT, check=True)
        except subprocess.CalledProcessError as exc:
            status = exc.returncode
            print(
                f"EasyWave exited with status {status}; attempting post-processing "
                "from available outputs.",
                file=sys.stderr,
            )
    try:
        validate_outputs(args.run_dir, args.max_abs_m)
    except Exception as exc:  # noqa: BLE001
        print(f"Validation warning: {exc}", file=sys.stderr)
    if not args.no_video:
        try:
            render_video(args.run_dir, args.grid, poi, args.video, args.color_limit_m,
                         args.fps, args.logo, args.max_abs_m)
        except Exception as exc:  # noqa: BLE001
            print(f"Video render warning: {exc}", file=sys.stderr)
    if status:
        raise SystemExit(status)


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def add_common(parser):
    parser.add_argument("--grid", type=Path, required=False, help="Regional DSAA bathymetry grid")
    parser.add_argument("--poi", type=Path, required=False, help="POI file: NAME LONGITUDE LATITUDE")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--config-json", metavar="PATH",
                        help="Load a scenario_config.json to fill in source/grid/logo paths automatically")
    parser.add_argument("--source-lon", type=float)
    parser.add_argument("--source-lat", type=float)
    parser.add_argument("--source-grid", type=Path, help="Use an already generated DSAA initial sea-surface grid, e.g. Okada/fault source")
    parser.add_argument("--volcano-name", help="Volcano NAME or NUMBER from --volcano-csv")
    parser.add_argument("--volcano-csv", type=Path, default=COURSE_VOLCANO_CSV)
    parser.add_argument("--amplitude-m", type=float)
    parser.add_argument("--inner-km", type=float)
    parser.add_argument("--outer-km", type=float)
    parser.add_argument("--azimuth-deg", type=float, default=0.0)
    parser.add_argument("--min-depth-m", type=float, default=20.0)
    parser.add_argument(
        "--source-shape", choices=("uplift", "balanced"), default=None,
        help="uplift is the stable default; balanced includes a negative caldera lobe",
    )
    parser.add_argument(
        "--relative-cutoff", type=float, default=0.01,
        help="Set source values below this fraction of the peak amplitude to zero",
    )


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    prepare_parser = sub.add_parser("prepare", help="Create grid-aligned source and POI files")
    add_common(prepare_parser)

    run_parser = sub.add_parser("run", help="Prepare, run EasyWave, validate, and render")
    add_common(run_parser)
    run_parser.add_argument("--easywave")
    run_parser.add_argument("--earthquake-mw", type=float,
                            help="Use a magnitude-based earthquake proxy source (Mw 5.0-9.5)")
    run_parser.add_argument("--duration-min", type=int, default=300)
    run_parser.add_argument("--progress-min", type=int, default=10)
    run_parser.add_argument("--propagation-min", type=int, default=5)
    run_parser.add_argument("--max-abs-m", type=float, default=20.0)
    run_parser.add_argument("--color-limit-m", type=float, default=1.0)
    run_parser.add_argument("--fps", type=int, default=8)
    run_parser.add_argument("--video", type=Path, default=Path("volcano_tsunami.mp4"))
    run_parser.add_argument("--logo", type=Path)
    run_parser.add_argument("--no-video", action="store_true")

    render_parser = sub.add_parser("render", help="Validate and render existing EasyWave SSH grids")
    render_parser.add_argument("--run-dir", type=Path, required=True)
    render_parser.add_argument("--grid", type=Path, required=True)
    render_parser.add_argument("--poi", type=Path, required=True)
    render_parser.add_argument("--video", type=Path, required=True)
    render_parser.add_argument("--logo", type=Path)
    render_parser.add_argument("--color-limit-m", type=float, default=1.0)
    render_parser.add_argument("--max-abs-m", type=float, default=20.0)
    render_parser.add_argument("--fps", type=int, default=8)

    list_parser = sub.add_parser("list-volcanoes", help="List volcano catalog entries")
    list_parser.add_argument("--volcano-csv", type=Path, default=COURSE_VOLCANO_CSV)
    list_parser.add_argument("--filter", default="")

    eq_parser = sub.add_parser("earthquake-proxy", help="Print earthquake proxy source parameters for a given Mw")
    eq_parser.add_argument("magnitude", type=float, help="Moment magnitude Mw (5.0-9.5)")

    return parser


def main():
    args = build_parser().parse_args()

    # Defaults that apply after config-json overlay
    if hasattr(args, "amplitude_m") and args.amplitude_m is None:
        args.amplitude_m = 1.0
    if hasattr(args, "inner_km") and args.inner_km is None:
        args.inner_km = 25.0
    if hasattr(args, "outer_km") and args.outer_km is None:
        args.outer_km = 65.0
    if hasattr(args, "source_shape") and args.source_shape is None:
        args.source_shape = "uplift"

    if args.command == "prepare":
        # Require --grid and --poi unless a config-json supplies them
        apply_config_json(args)
        if not args.grid:
            build_parser().parse_args(["prepare", "--help"])
        if not args.poi:
            build_parser().parse_args(["prepare", "--help"])
        prepare(args)

    elif args.command == "run":
        run_model(args)

    elif args.command == "render":
        render_video(args.run_dir, args.grid, args.poi, args.video, args.color_limit_m,
                     args.fps, args.logo, args.max_abs_m)

    elif args.command == "list-volcanoes":
        needle = args.filter.strip().lower()
        catalog = load_volcano_catalog(args.volcano_csv)
        if not catalog:
            print(f"Volcano catalog not found: {args.volcano_csv}", file=sys.stderr)
            raise SystemExit(2)
        for record in catalog:
            haystack = " ".join(str(record.get(key, "")) for key in ("number", "name", "type", "location")).lower()
            if needle and needle not in haystack:
                continue
            print(
                f"{record['number']}\t{record['name']}\t"
                f"{float(record['lon']):.3f}\t{float(record['lat']):.3f}\t"
                f"{record['type']}\t{record['location']}"
            )

    elif args.command == "earthquake-proxy":
        proxy = estimate_earthquake_proxy(args.magnitude)
        print(f"Earthquake Mw {args.magnitude:.1f} proxy source parameters:")
        for key, value in proxy.items():
            print(f"  {key}: {value}")
        print("Note: this is a simplified proxy. Use a fault model for scientific studies.")


if __name__ == "__main__":
    main()
