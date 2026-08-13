# FJ-TDSS Architecture Baseline

## Purpose

FJ-TDSS is the Fiji National Tsunami Decision Support System. It supports operational tsunami scenario building, scientific source modelling, EasyWave simulation, product generation, and duty officer review.

## Current M7 Runtime

- Web/API: FastAPI application in `backend/app/main.py`
- Runtime: Docker Compose service on port `8148`
- Run storage: `runs/<timestamp>_<name>_<type>/`
- Configuration: `config/tdss_config.json`
- Default POIs: `config/default_pois.poi`
- Scientific modules: `engine/easywave`, `engine/okada`, `engine/products`
- SeisComP bridge: `seiscomp/easywave_event_hook.py`

## Production Target

The production system should evolve into the following bounded modules:

- `backend`: REST API, auth, audit log, job lifecycle, product registry
- `frontend`: React/TypeScript operator interface
- `engine`: Okada, EasyWave, volcano, landslide, products
- `integrations`: SeisComP, GAPS, OpenTopography/GEBCO
- `database`: PostgreSQL/PostGIS schema and migrations
- `docker`: deployment and operational runtime files
- `docs`: operator manuals, engineering notes, release notes
- `tests`: API, engine, product, and integration tests
- `scripts`: import, maintenance, packaging, and release scripts

## Operational Data Flow

1. Event arrives from SeisComP/GAPS or is entered manually by a Duty Officer.
2. Scenario Builder validates source parameters and POI coverage.
3. Okada/volcano/landslide engine generates an initial water surface.
4. Grid selector chooses cached bathymetry or requests OpenTopography/GEBCO data.
5. EasyWave runs asynchronously through Redis workers.
6. Products are generated and indexed.
7. Duty Officer reviews the bulletin package.
8. Approved products are issued and archived.

## Map Coordinate Rule

The scientific model uses normal longitude in EPSG:4326, `-180` to `180`.
The operational map may display western longitudes shifted east across the dateline, for example:

- Model longitude: `-173.89`
- Display longitude: `186.11`

This is display-only. Scenario JSON and model inputs must keep the model longitude.

## Immediate Engineering Priorities

1. Split the monolithic FastAPI app into routers and service modules.
2. Add PostgreSQL/PostGIS and persist runs, POIs, sources, products, and users.
3. Add Redis/RQ or Celery workers for EasyWave and product jobs.
4. Add role-based authentication: Admin, Duty Officer, Scientist, Read-only.
5. Replace file-only product discovery with a database-backed product registry.
6. Add API and engine tests before expanding the source models.

