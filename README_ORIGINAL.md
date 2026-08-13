# Fiji NTWC TDSS - Milestone 7 Operational Map and EasyWave Bridge

Milestone 7 provides a map-first workflow for creating tsunami model scenarios, writing WSL-ready EasyWave run folders, and tracking operational products for Fiji, Tonga, and Vanuatu.

## Port Plan

- GAPS / SeisComP: `8080` - do not change.
- TDSS M1: `8088`
- TDSS M2: `8098`
- TDSS M3: `8108`
- TDSS M4: `8118`
- TDSS M5: `8128`
- TDSS M6: `8138`
- TDSS M7: `8148`

## Start The System

```bash
cd /mnt/c/Users/saula.mule/Downloads/FJ_TDSS_M6_FIXED
docker compose build
docker compose up -d
```

Open:

```text
http://localhost:8148
http://localhost:8148/map
http://localhost:8148/runs
http://localhost:8148/products
http://localhost:8148/health
```

## Create A Scenario

1. Open `/map`.
2. Enter source type and source parameters. Defaults are set to `manual_okada_test` with lat `-18.22`, lon `178.42`, Mw `8.1`, depth `12`, strike `205`, dip `45`, rake `90`, length `305`, width `101`, slip `4.47`.
3. Click the map or drag the source marker to update latitude and longitude.
4. Edit the POI text area if you need more locations. Each line is `NAME LON LAT`.
5. Click `Create Scenario`.

The system creates `runs/YYYYMMDD_HHMMSS_<scenario_name>_<source_type>` and writes:

- `scenario.json`
- `scenario.poi`
- `run_in_wsl.sh`
- `README.txt`
- `status.json`

## Run EasyWave From WSL

After creating a run, execute the generated script in Ubuntu WSL:

```bash
cd /mnt/c/Users/saula.mule/Downloads/FJ_TDSS_M6_FIXED
bash runs/<RUN_ID>/run_in_wsl.sh
```

The script generates an Okada source grid, runs EasyWave with the configured bathymetry grid, and then attempts to summarize POI results. It intentionally uses `--no-video` during automated runs so products can be generated quickly and safely.

## Change Source Or Bathymetry

- Source parameters are entered on `/map` and stored in `scenario.json`.
- For earthquake sources, set lat, lon, Mw, depth, strike, dip, rake, length, width, and slip.
- For volcano, landslide, or historical screening sources, use the same form and set the source type accordingly.
- To use another bathymetry grid, update `default_grid_wsl` in `config/tdss_config.json` or pass a different `grid_wsl` value from the form.
- The grid must be readable inside WSL and compatible with EasyWave.

## POI Summary And More POIs

POIs are stored in `scenario.poi`. To add more, append lines in this format:

```text
LOCATION_NAME LONGITUDE LATITUDE
```

Example:

```text
ROTUMA 177.05 -12.50
```

After EasyWave finishes, `/products` and `/runs/<RUN_ID>` check for `eWave.poi.summary` or `poi_wave_summary.csv`. If neither exists, rerun the generated WSL script or run:

```bash
python3 engine/products/summarize_poi_run.py runs/<RUN_ID>
```

## Troubleshooting

- If `http://localhost:8148` does not open, run `docker compose ps` and `docker compose logs fj-tdss`.
- If GAPS stops working, confirm TDSS is not using port `8080`.
- If WSL cannot find files, update `project_root_wsl` in `config/tdss_config.json`.
- If EasyWave fails, check the run folder log `tdss_wsl_run.log`.
- If POI products are missing, verify `scenario.poi` exists and the EasyWave run completed.

All scientific outputs require review before operational decision-making.
