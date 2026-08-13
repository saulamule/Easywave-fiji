# FJ-TDSS Phase 1 Backlog

## Milestone 0.8.0 - Stabilize M7

- Confirm Docker Compose starts cleanly on port `8148`.
- Keep GAPS/SeisComP reserved on port `8080`.
- Add Tonga Mw8.5 operational test to the scenario map.
- Add GeoJSON map layer endpoint for POIs, volcanoes, stations, and earthquake sources.
- Add clear run folder links and product availability states.

## Milestone 0.9.0 - Backend Foundation

- Create FastAPI routers: `runs`, `scenarios`, `map`, `products`, `health`, `seiscomp`, `settings`.
- Add application settings module with environment variable overrides.
- Add structured logging with per-run correlation IDs.
- Add PostgreSQL/PostGIS service to Docker Compose.
- Add database migrations.
- Persist users, roles, runs, POIs, sources, products, and audit events.

## Milestone 0.10.0 - Jobs and Engine

- Add Redis service to Docker Compose.
- Move EasyWave execution into background workers.
- Store job status as queued, running, failed, complete, cancelled.
- Add Okada finite-fault preview output as GeoJSON and PNG.
- Add volcano source generation from SATREPS catalogue entries.
- Add landslide source placeholder with validated parameter schema.

## Milestone 0.11.0 - Frontend Foundation

- Create React + TypeScript frontend.
- Add pages: Dashboard, Scenario Builder, Products, Settings, Health, SeisComP Import.
- Replace placeholder map with Leaflet.
- Add dateline-aware map display for Fiji/Tonga/Vanuatu.
- Add editable earthquake source form with strike, dip, rake, slip, length, width, depth, Mw.

## Milestone 0.12.0 - Products

- Generate ETA table CSV.
- Generate maximum wave-height table CSV.
- Generate HTML bulletin.
- Generate Word bulletin.
- Generate PDF bulletin.
- Generate PowerPoint briefing.
- Generate GeoJSON and KMZ products.
- Add product completeness checks to every run.

## Acceptance Criteria for Phase 1

- A Duty Officer can create an earthquake, volcano, or landslide scenario from the browser.
- A Scientist can edit detailed source parameters.
- A Read-only user can view runs and products without changing data.
- EasyWave jobs run in the background and survive browser refreshes.
- Every completed run has a product summary and clear missing-product warnings.
- The Tonga Mw8.5 test scenario can be rerun from the map or Scenario Builder.

