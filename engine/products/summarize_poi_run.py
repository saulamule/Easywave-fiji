#!/usr/bin/env python3
"""Create a POI wave summary from one EasyWave run folder.

Usage:
    python3 summarize_poi_run.py /path/to/run_dir [--csv-only] [--md-only]

The script looks for the POI list in this order:
  1. fiji_tonga_normalized.poi  (grid-filtered, written by the runner — preferred)
  2. scenario.poi               (raw form output)
  3. Any *.poi file in the run folder

It reads eWave.poi.summary for ETA and max-wave values and handles the
common problem of EasyWave reporting 'inf' when a POI was not reached or
the model became unstable at that cell.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# POI file discovery
# ---------------------------------------------------------------------------

def _find_poi_file(run_dir: Path) -> Path | None:
    """Return the best available POI file, preferring the normalised version."""
    for candidate in (
        run_dir / "fiji_tonga_normalized.poi",
        run_dir / "scenario.poi",
    ):
        if candidate.exists():
            return candidate
    others = sorted(run_dir.glob("*.poi"))
    return others[0] if others else None


def read_scenario_pois(path: Path) -> list[tuple[str, float, float]]:
    pois: list[tuple[str, float, float]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 3:
            try:
                pois.append((parts[0], float(parts[1]), float(parts[2])))
            except ValueError:
                continue
    return pois


# ---------------------------------------------------------------------------
# eWave.poi.summary parsing
# ---------------------------------------------------------------------------

def read_easywave_summary(path: Path) -> dict[str, dict[str, str]]:
    """Parse eWave.poi.summary into {NAME: {eta_min, max_wave_m}}."""
    rows: dict[str, dict[str, str]] = {}
    if not path.exists():
        return rows
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        # Skip the header line "ID ETA EWH" and blank/comment lines
        if not line or line.startswith("#") or line.upper().startswith("ID"):
            continue
        parts = line.split()
        if len(parts) >= 3:
            rows[parts[0]] = {"eta_min": parts[1], "max_wave_m": parts[2]}
    return rows


def _is_finite_str(text: str) -> bool:
    """Return True if text parses to a finite number."""
    try:
        return math.isfinite(float(text))
    except (ValueError, TypeError):
        return False


def _clean_value(text: str) -> tuple[str, str]:
    """Return (display_value, note_fragment) for a single numeric field.

    Returns empty string and a note if the value is inf/nan/non-finite,
    so callers know to flag the row.
    """
    if not text:
        return "", ""
    try:
        v = float(text)
    except ValueError:
        return text, ""
    if not math.isfinite(v):
        return "", "non-finite"
    return f"{v:.3f}".rstrip("0").rstrip("."), ""


# ---------------------------------------------------------------------------
# poi_accepted.lst parsing (provides model cell depth and distance)
# ---------------------------------------------------------------------------

def read_poi_accepted(path: Path) -> dict[str, dict[str, str]]:
    """Parse poi_accepted.lst into {NAME: {model_lon, model_lat, depth_m, dist_km}}."""
    result: dict[str, dict[str, str]] = {}
    if not path.exists():
        return result
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("ID"):
            continue
        parts = line.split()
        # Format: ID lon lat  lonIJ latIJ depthIJ  dist[km]
        if len(parts) >= 7:
            result[parts[0]] = {
                "model_lon": parts[3],
                "model_lat": parts[4],
                "depth_m": parts[5],
                "dist_km": parts[6],
            }
    return result


# ---------------------------------------------------------------------------
# eWave.poi.ssh parsing (full time series — used to extract peak wave)
# ---------------------------------------------------------------------------

def read_poi_ssh_timeseries(path: Path) -> dict[str, list[tuple[float, float]]]:
    """Parse eWave.poi.ssh into {NAME: [(time_sec, ssh_m), ...]}."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return {}

    # First line is a header: "Time(sec) POI1 POI2 ..."
    header = lines[0].split()
    if len(header) < 2 or header[0].lower() not in ("time(sec)", "time"):
        return {}
    poi_names = header[1:]
    series: dict[str, list[tuple[float, float]]] = {n: [] for n in poi_names}

    for raw in lines[1:]:
        parts = raw.split()
        if len(parts) < 2:
            continue
        try:
            t = float(parts[0])
        except ValueError:
            continue
        for i, name in enumerate(poi_names):
            if i + 1 < len(parts):
                try:
                    v = float(parts[i + 1])
                    if math.isfinite(v):
                        series[name].append((t, v))
                except ValueError:
                    pass
    return series


def _timeseries_stats(ts: list[tuple[float, float]]) -> dict[str, str]:
    """Compute peak stats from a (time_sec, ssh_m) time series."""
    if not ts:
        return {}
    abs_vals = [(abs(v), t, v) for t, v in ts]
    peak_abs, peak_t, peak_signed = max(abs_vals)
    peak_t_min = peak_t / 60.0

    # First arrival: first time abs(ssh) >= 0.001 m (EasyWave ssh_arrival default)
    arrivals_001 = [t for t, v in ts if abs(v) >= 0.001]
    arrivals_010 = [t for t, v in ts if abs(v) >= 0.10]

    return {
        "peak_signed_m": f"{peak_signed:.4f}",
        "peak_abs_m": f"{peak_abs:.4f}",
        "peak_time_min": f"{peak_t_min:.1f}",
        "first_001_min": f"{arrivals_001[0] / 60.0:.1f}" if arrivals_001 else "",
        "first_010_min": f"{arrivals_010[0] / 60.0:.1f}" if arrivals_010 else "",
    }


# ---------------------------------------------------------------------------
# Main output writer
# ---------------------------------------------------------------------------

def write_outputs(run_dir: Path, write_csv: bool = True, write_md: bool = True) -> None:
    poi_file = _find_poi_file(run_dir)
    if poi_file is None:
        print(f"Warning: no POI file found in {run_dir}. Outputs will have no rows.", file=sys.stderr)
        pois: list[tuple[str, float, float]] = []
    else:
        print(f"Using POI file: {poi_file.name}")
        pois = read_scenario_pois(poi_file)

    summary    = read_easywave_summary(run_dir / "eWave.poi.summary")
    accepted   = read_poi_accepted(run_dir / "poi_accepted.lst")
    timeseries = read_poi_ssh_timeseries(run_dir / "eWave.poi.ssh")

    if not summary:
        print(
            "Warning: eWave.poi.summary not found. "
            "ETA and max-wave columns will be empty. "
            "Run EasyWave with -poi_report first.",
            file=sys.stderr,
        )

    # Tally inf/non-finite rows for the summary banner
    inf_count = 0
    not_reached_count = 0

    rows_out = []
    for name, lon, lat in pois:
        sw = summary.get(name, {})
        ac = accepted.get(name, {})
        ts = timeseries.get(name, [])
        ts_stats = _timeseries_stats(ts)

        eta_raw    = sw.get("eta_min", "")
        wave_raw   = sw.get("max_wave_m", "")

        eta_str, eta_flag   = _clean_value(eta_raw)
        wave_str, wave_flag = _clean_value(wave_raw)

        # Diagnose the cause of missing / bad values
        note = ""
        if not sw:
            note = "POI not in eWave.poi.summary — may be outside grid or not reached"
            not_reached_count += 1
        elif eta_flag or wave_flag:
            note = (
                "EasyWave reported a non-finite (inf/nan) wave height. "
                "Likely causes: (1) the wave had not reached this POI within the "
                "simulation duration — increase --duration-min; "
                "(2) model instability at a very shallow cell — check grid depth "
                f"at this point ({ac.get('depth_m', '?')} m, "
                f"{ac.get('dist_km', '?')} km from requested coord); "
                "(3) source amplitude too large."
            )
            inf_count += 1
        elif not eta_str and not wave_str and sw:
            note = "Values present in summary but could not be parsed"

        rows_out.append({
            "name": name,
            "lon": lon,
            "lat": lat,
            "model_lon": ac.get("model_lon", ""),
            "model_lat": ac.get("model_lat", ""),
            "depth_m": ac.get("depth_m", ""),
            "dist_km": ac.get("dist_km", ""),
            "eta_min": eta_str,
            "max_wave_m": wave_str,
            "peak_signed_m": ts_stats.get("peak_signed_m", ""),
            "peak_abs_m": ts_stats.get("peak_abs_m", ""),
            "peak_time_min": ts_stats.get("peak_time_min", ""),
            "first_001_min": ts_stats.get("first_001_min", ""),
            "first_010_min": ts_stats.get("first_010_min", ""),
            "note": note,
        })

    if inf_count:
        print(
            f"Warning: {inf_count} POI(s) had non-finite EasyWave values (inf/nan). "
            "These are flagged in the 'note' column. "
            "Most likely the simulation duration was too short for the wave to reach those points, "
            "or the model became unstable at a very shallow cell.",
            file=sys.stderr,
        )
    if not_reached_count:
        print(
            f"Info: {not_reached_count} POI(s) were not found in eWave.poi.summary. "
            "They may be outside the grid or were rejected by EasyWave.",
            file=sys.stderr,
        )

    if write_csv:
        csv_path = run_dir / "poi_wave_summary.csv"
        fieldnames = [
            "poi", "longitude", "latitude",
            "model_lon", "model_lat", "depth_m", "dist_km",
            "eta_min_easywave", "max_wave_m_easywave",
            "peak_signed_m", "peak_abs_m", "peak_time_min",
            "first_001_min", "first_010_min",
            "note",
        ]
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows_out:
                writer.writerow({
                    "poi":                r["name"],
                    "longitude":          f"{r['lon']:.6f}",
                    "latitude":           f"{r['lat']:.6f}",
                    "model_lon":          r["model_lon"],
                    "model_lat":          r["model_lat"],
                    "depth_m":            r["depth_m"],
                    "dist_km":            r["dist_km"],
                    "eta_min_easywave":   r["eta_min"],
                    "max_wave_m_easywave": r["max_wave_m"],
                    "peak_signed_m":      r["peak_signed_m"],
                    "peak_abs_m":         r["peak_abs_m"],
                    "peak_time_min":      r["peak_time_min"],
                    "first_001_min":      r["first_001_min"],
                    "first_010_min":      r["first_010_min"],
                    "note":               r["note"],
                })
        print(f"Wrote {csv_path}")

    if write_md:
        md_path = run_dir / "poi_wave_summary.md"
        lines = [
            "# POI Wave Summary",
            "",
            "ETA and max-wave values come from EasyWave's `eWave.poi.summary`.",
            "Peak values come from the full `eWave.poi.ssh` time series where available.",
            "**These are modelled offshore/near-coast wave signals — not land inundation depth.**",
            "",
        ]

        if inf_count:
            lines += [
                f"> ⚠️ **{inf_count} POI(s) show non-finite values (inf/nan).**",
                "> Likely cause: the wave had not reached those points within the simulation",
                "> duration, or the model became unstable at a very shallow cell.",
                "> See the `note` column in the CSV for details per POI.",
                "> **Fix:** increase `--duration-min` (e.g. to 360 or 480) and rerun.",
                "",
            ]

        if not_reached_count:
            lines += [
                f"> ℹ️ **{not_reached_count} POI(s) not found in EasyWave summary.**",
                "> They may be outside the bathymetry grid or were rejected by EasyWave.",
                "> Check `poi_omitted_outside_grid.lst` and `poi_rejected.lst`.",
                "",
            ]

        lines += [
            "| POI | ETA min | Max wave m | Peak abs m | Peak time min | Depth m | Dist km | Note |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
        for r in rows_out:
            note_short = "⚠️ inf/nan" if "non-finite" in r["note"] else (
                "⚠️ not in summary" if "not in eWave" in r["note"] else ""
            )
            lines.append(
                f"| {r['name']} "
                f"| {r['eta_min']} "
                f"| {r['max_wave_m']} "
                f"| {r['peak_abs_m']} "
                f"| {r['peak_time_min']} "
                f"| {r['depth_m']} "
                f"| {r['dist_km']} "
                f"| {note_short} |"
            )

        if not summary:
            lines += [
                "",
                "No `eWave.poi.summary` file was found yet. Run EasyWave first, then rerun:",
                "",
                f"`python3 summarize_poi_run.py {run_dir}`",
            ]

        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {md_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", help="Path to an EasyWave run folder")
    parser.add_argument("--csv-only", action="store_true", help="Write only the CSV output")
    parser.add_argument("--md-only",  action="store_true", help="Write only the Markdown output")
    args = parser.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    if not run_dir.exists():
        print(f"Run folder does not exist: {run_dir}", file=sys.stderr)
        return 2

    write_outputs(run_dir, write_csv=not args.md_only, write_md=not args.csv_only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
