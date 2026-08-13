# Fiji National Tsunami Decision Support System

FJ-TDSS M8 is an operational prototype that connects scenario entry, Okada
finite-fault source generation, EasyWave propagation, Fiji/Tonga POIs, product
summaries, maps, videos, and warning bulletin drafts in one web application.

## Quick start

Requirements:

- Docker Desktop with WSL 2 integration
- Ubuntu on WSL
- A licensed/installed EasyWave executable and compatible bathymetry grid

From WSL:

```bash
cd /mnt/c/path/to/Easywave-fiji
docker compose up --build
```

Open `http://127.0.0.1:8150/`.

The application writes each scenario into `runs/<run-id>/` and creates the WSL
runner used to execute EasyWave. Model executables, bathymetry grids, and large
generated grids are intentionally excluded from this repository.

## Documentation

- [Country handover guide](README_COUNTRY_HANDOVER.md)
- [Recipient setup checklist](RECIPIENT_SETUP_CHECKLIST.md)
- [Architecture baseline](docs/ARCHITECTURE_BASELINE.md)
- [Production roadmap](docs/PRODUCTION_ROADMAP.md)
- [Suva nesting-grid design](docs/suva_nesting_grid_system.md)
- [External model integrations](docs/external_model_integrations.md)

## Release

Current version: **M8 / v0.8.0**

The repository includes compact sample outputs from the Tonga Mw 8.5 test so
recipients can review POI summaries, maps, a simulation video, and warning
bulletins without downloading large EasyWave result grids.

## Scientific and operational notice

This software is under active development. Results must be reviewed by trained
scientists and authorized duty officers before operational use or public release.
It is not a replacement for validated national procedures or official warning
authority decisions.
