# Milestone 7 - Operational Map and EasyWave Bridge

M7 adds an operational Leaflet map, Fiji/Tonga/Vanuatu POI defaults, source parameter form, WSL run-folder generation, and product readiness pages.

## Main URLs

- `/` dashboard
- `/map` map-first scenario creator
- `/runs` run archive
- `/runs/{run_id}` run detail and WSL command
- `/products` product readiness
- `/health` service and path health

## Run Folder Contract

Each scenario creates a unique folder under `runs` named:

```text
YYYYMMDD_HHMMSS_<scenario_name>_<source_type>
```

Required files are `scenario.json`, `scenario.poi`, `run_in_wsl.sh`, `README.txt`, and `status.json`.

## EasyWave Bridge

`run_in_wsl.sh` runs from the real WSL project path, generates `okada_initial_surface.grd`, runs EasyWave with the configured bathymetry grid, and attempts POI summary generation. It avoids container-only working directories.
