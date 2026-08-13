# Fiji NTWC Tsunami Decision Support System M8

Country-sharing release package for evaluation, training, and adaptation by partner tsunami warning centres.

Official collaboration repository: https://github.com/saulamule/Easywave-fiji

See `UPSTREAM_REPOSITORY.md` for the packaged commit and synchronization status.

## What This Package Contains

- FastAPI web application for scenario creation, run review, products, health, settings, and map workflow.
- Docker Compose deployment using host port `8150`.
- EasyWave run-folder generation for WSL/Linux execution.
- Okada finite-fault source generation for earthquake scenarios.
- Volcano, landslide, and historical scenario placeholders for operational workflow development.
- POI management through scenario forms and `.poi` files.
- Automatic product detection and generation:
  - POI summaries
  - Warning bulletins
  - Basic bulletin draft
  - Product manifest
  - Map previews
  - Simulation video detection
- Suva nested-grid configuration notes for propagation and future inundation modelling.
- Sample Tonga Mw 8.5 products in `sample_products/`.

## Minimum Requirements

- Windows 10/11 with WSL2 Ubuntu, or Linux.
- Docker Desktop or Docker Engine with Compose.
- Python is installed inside the Docker image.
- EasyWave installed separately in WSL/Linux.
- Bathymetry grids available in WSL/Linux paths.

This package does not include large bathymetry grids, raw EasyWave `.ssh` outputs, or full inundation grids. Those should be installed locally by each country because they are large and country-specific.

## Start The Web Application

From the package folder:

```bash
docker compose up --build -d
```

Open:

```text
http://127.0.0.1:8150/
```

Useful pages:

```text
http://127.0.0.1:8150/map
http://127.0.0.1:8150/runs
http://127.0.0.1:8150/products
http://127.0.0.1:8150/settings
http://127.0.0.1:8150/health
```

## Create A Scenario

1. Open `/map`.
2. Select source type: earthquake, volcano, landslide, or historical.
3. Enter source parameters.
4. For earthquakes, enter:
   - Latitude
   - Longitude
   - Mw
   - Depth
   - Length
   - Width
   - Strike
   - Dip
   - Rake
   - Slip
5. Edit or paste POIs in the POI text box.
6. Click `Create Scenario`.

The application writes a run folder under:

```text
runs/<RUN_ID>/
```

## Run EasyWave

The run folder contains:

```text
run_in_wsl.sh
run_from_windows.bat
scenario.json
scenario.poi
README.txt
```

From WSL:

```bash
cd /mnt/c/path/to/FJ_TDSS_M8_COUNTRY_SHARE
bash runs/<RUN_ID>/run_in_wsl.sh
```

After the run finishes, refresh the run page. The system detects model outputs and builds products automatically.

## Change Bathymetry Grid

Edit:

```text
config/tdss_config.json
```

Key fields:

```json
"default_grid_wsl": "/path/to/propagation_grid.grd",
"default_propagation_grid_wsl": "/path/to/propagation_grid.grd",
"default_inundation_grid_wsl": "/path/to/high_resolution_coastal_grid.grd"
```

The paths must be valid inside WSL/Linux, not only Windows.

## Change Or Increase POIs

POIs use this format:

```text
NAME LONGITUDE LATITUDE
```

Example:

```text
SUVA 178.4419 -18.1416
NUKUALOFA -175.2049 -21.1393
```

Ways to add POIs:

- Paste more lines into the scenario form before creating a run.
- Edit `config/default_pois.poi` to change the default POI list for future scenarios.
- Edit a specific run file: `runs/<RUN_ID>/scenario.poi`, then rerun EasyWave.

## Warning Bulletins

Each completed run can produce:

```text
warning_bulletin.txt
warning_bulletin.html
bulletin_draft.txt
```

Threat levels are draft operational guidance only and must be reviewed by a duty officer.

Current draft thresholds:

```text
>= 3.0 m   WARNING
>= 1.0 m   WATCH
>= 0.3 m   ADVISORY
>= 0.05 m  INFORMATION
< 0.05 m   NO SIGNIFICANT THREAT
missing/non-finite values REVIEW REQUIRED
```

## Adapting For Another Country

Recommended changes:

1. Replace `config/default_pois.poi` with national POIs.
2. Update bathymetry grid paths in `config/tdss_config.json`.
3. Update nesting profiles for the country’s target coastal zones.
4. Replace logos and bulletin wording with national warning-centre branding.
5. Test one earthquake, one volcano, one historical, and one landslide scenario.
6. Validate model outputs against local operating procedures before operational use.

## Important Scientific Note

This is a decision-support prototype moving toward production readiness. It does not replace scientific review, duty officer judgement, official SOPs, or validated national tsunami warning procedures.
