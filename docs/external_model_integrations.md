# External Model Integrations

FJ-TDSS M8 keeps EasyWave as the operational tsunami runner. The PTHA18 and COMCOT downloads are useful, but they should be integrated as separate model families instead of being mixed directly into the EasyWave run path.

## PTHA18

Source package:

- `C:\Users\saula.mule\Downloads\ptha-master.zip`
- Project title from metadata: PTHA18 source-code repository and data access scripts
- Upstream project: https://github.com/GeoscienceAustralia/ptha
- License: BSD 3-Clause

Primary role in FJ-TDSS:

- Probabilistic tsunami hazard assessment.
- Earthquake source-zone libraries.
- Synthetic earthquake catalogues.
- Hazard curves and annual exceedance products.
- Scenario deaggregation and historical/scenario library support.

Important boundary:

PTHA18 is not the real-time operational propagation runner for M8. It can generate or organize earthquake sources and hazard information, and some workflows can generate Okada/Kajiura-filtered initial conditions. Those products can later feed the FJ-TDSS source library or an offline hazard module.

Recommended integration path:

1. Add a `ptha` integration module that reads source-zone and event metadata.
2. Export selected PTHA events into FJ-TDSS scenario JSON.
3. Convert PTHA initial-condition rasters into EasyWave-compatible GRD files when needed.
4. Store hazard curves and scenario families in PostGIS for map display and search.
5. Keep real-time SeisComP-triggered events on the Okada + EasyWave operational path.

## COMCOT

Source package:

- `C:\Users\saula.mule\Downloads\COMCOT-master.zip`
- Files observed: `comcot.ctl`, `comcot_bathy.dep`, `comcot_ini.dep`, `comcot_picture.py`

Primary role in FJ-TDSS:

- Optional alternate propagation/inundation solver.
- Useful reference for multi-layer nested grid control files.
- Candidate engine for future nonlinear coastal or inundation experiments.

Important boundary:

COMCOT is not wired into M8 automation yet. M8 stores the Suva R1-R4 nesting profile and currently runs an operational split:

- R1: basin propagation.
- R4: coastal/inundation POI extraction.

COMCOT's control-file model supports nested layers, so it is a good candidate for a future solver adapter when the R2/R3/R4 bathymetry assets and boundary-condition workflow are ready.

Recommended integration path:

1. Add an engine adapter that writes `comcot.ctl` from FJ-TDSS scenario JSON.
2. Convert GEBCO/SRTM grids into COMCOT `.dep` bathymetry format.
3. Convert Okada initial surfaces into COMCOT initial-condition files.
4. Run COMCOT in a separate job queue from EasyWave.
5. Parse COMCOT outputs into the same product contract used by EasyWave: POI summaries, maximum wave grids, maps, videos, and bulletins.

## TsuCAT

Registered assets:

- `D:\Tsucat\TsuCAT_4_3_2_Linux.jar`
- `D:\Tsucat\TsuCAT_4_3_2_Windows.exe`
- `D:\Tsucat\TsuCATManual4.3.2.pdf`

Primary role in FJ-TDSS:

- External tsunami catalogue and decision-support reference.
- Offline comparison against historical or catalogue scenarios.
- Supporting duty-officer review when a live event resembles a known tsunami source.

Important boundary:

TsuCAT is registered as a reference tool, not as the automated M8 model runner. EasyWave remains the operational propagation path. A future adapter can import TsuCAT scenario metadata into the FJ-TDSS historical/scenario library.

## Fiji 20 m DEM

Registered asset:

- `D:\fiji_20m_dem.zip`

Primary role in FJ-TDSS:

- High-resolution land elevation source for Fiji coastal grids.
- Candidate elevation layer for Suva R4 and other future inundation target areas.
- Input to preprocessing workflows that merge GEBCO bathymetry with coastal topography.

Important boundary:

The DEM is not used directly by EasyWave until it is unpacked, projected, clipped, cleaned, and converted into the grid format required by the selected inundation workflow. For Suva, it should be prepared into the R4 coastal grid after verifying datum, projection, coastline alignment, and nodata handling.

Recommended integration path:

1. Unpack the DEM into a managed data directory.
2. Confirm projection, vertical datum, cell size, and nodata values.
3. Reproject or resample to the target R4 grid definition.
4. Merge with GEBCO_2023 bathymetry at the coastline.
5. Export validated grids for EasyWave/COMCOT/MOST-style inundation experiments.

## Atlas

Registered asset:

- `D:\Atlas_windows-x64_3_8_1.exe`

Primary role in FJ-TDSS:

- External GIS/map product review tool.
- Useful for visual checking of generated maps, DEM coverage, coastlines, and output layers.

Important boundary:

Atlas is not part of the automated FastAPI run path. It is registered so the project tracks it as an installed mapping/review tool.

## Product Contract

Any external engine must produce or be converted into the same FJ-TDSS output set:

- `scenario.json`
- POI summary CSV and Markdown
- maximum wave grid
- arrival-time grid where available
- map previews
- simulation video
- bulletin draft
- run log

This keeps the Duty Officer workflow stable even if the scientific backend changes.
