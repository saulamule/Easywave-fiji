# Recipient Setup Checklist

Use this checklist when sharing FJ-TDSS M8 with another country or warning centre.

## Before First Run

- Install Docker.
- Install WSL2 Ubuntu or use a Linux workstation.
- Install EasyWave.
- Confirm EasyWave executable path.
- Prepare national bathymetry grid in GMT/GRD format.
- Prepare national POI list.
- Confirm Docker port `8150` is free.

## Configure

- Edit `config/tdss_config.json`.
- Set `project_root_wsl` to the recipient machine path.
- Set `easywave_executable_wsl`.
- Set propagation and inundation grid paths.
- Replace `config/default_pois.poi`.
- Update bulletin wording and warning-centre name if required.

## Test

- Start system with `docker compose up --build -d`.
- Open `http://127.0.0.1:8150/`.
- Create one earthquake scenario.
- Run generated `run_in_wsl.sh`.
- Confirm the run page shows:
  - POI summary
  - Warning bulletin
  - Map preview
  - Product manifest
  - Logs

## Operational Review

- Compare output against local SOPs.
- Validate POI coordinates.
- Validate bathymetry grid coverage.
- Review warning thresholds.
- Confirm who approves final bulletins.
- Do not issue public warnings directly from the draft products without duty officer review.

