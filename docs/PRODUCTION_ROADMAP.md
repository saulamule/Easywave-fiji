# Fiji NTWC Tsunami Decision Support System Roadmap

## Objective

FJ-TDSS is the operational decision support system for Fiji NTWC. It integrates event import, scientific source modelling, tsunami simulation, map visualization, and product generation into one reviewable workflow for duty officers and scientists.

Core integrations:

- SeisComP and GAPS event feeds
- EasyWave propagation modelling
- Okada finite-fault deformation
- Volcano and landslide source models
- GEBCO and OpenTopography bathymetry workflows
- SATREPS volcano catalogue
- Fiji NTWC operational bulletins and briefings

## Phase 1: Foundation

Deliver a usable operational web application.

- Backend: FastAPI REST API, PostgreSQL/PostGIS, Redis job queue, Docker Compose, authentication and role permissions.
- Frontend: React and TypeScript dashboard, scenario builder, products, settings, health, and SeisComP import pages.
- Scientific engine: EasyWave runner, Okada finite fault, volcano source model, landslide source model, product generator.
- Roles: Admin, Duty Officer, Scientist, Read-only.

## Phase 2: Interactive GIS Map

Replace the current operational preview map with a full GIS workspace.

- Basemap: GEBCO bathymetry, coastlines, Fiji/Tonga/Vanuatu boundaries, latitude/longitude grid, dateline-aware rendering.
- Layers: seismic stations, tide gauges, volcanoes, POIs, historical tsunami sources, wave propagation, maximum wave heights, arrival times.
- Tools: click epicentre, draw fault, rotate fault, edit strike/dip/rake, preview Okada deformation, run scenario.

## Phase 3: Operations Workflow

Standard operational flow:

```text
SeisComP event
  -> origin and magnitude
  -> Okada source generation
  -> grid selection from cache or OpenTopography
  -> EasyWave simulation
  -> products generated
  -> Duty Officer review
  -> bulletin issued
```

## Phase 4: Products

Every completed run should automatically produce:

- ETA tables in CSV
- Maximum wave-height tables
- Wave-height, arrival-time, and deformation maps
- MP4 animations
- Word, PDF, and HTML bulletins
- PowerPoint briefing
- KMZ, GeoJSON, and shapefiles

## Phase 5: Historical Library

Maintain searchable, rerunnable scenarios:

- 1953 Suva tsunami
- 2009 Samoa tsunami
- 2022 Hunga Tonga
- Matthew/Hunter
- Nabukelevu
- Yasur
- Other SATREPS scenarios

## Phase 6: Monitoring

Dashboard panels should show:

- SeisComP connection
- GAPS status
- EasyWave status
- OpenTopography connectivity
- Disk usage
- CPU and RAM
- Running jobs
- Recent errors

## Engineering Practice

Use a private GitHub or GitLab repository as the source of truth.

- Develop with Docker Compose.
- Use feature branches for modules.
- Track work with issues and milestones.
- Publish tagged releases such as `v0.1.0`, `v0.2.0`, and `v1.0.0`.
- Keep release ZIP files as generated artifacts, not as the main development history.

## Target Repository Layout

```text
fj-tdss/
  backend/
  frontend/
  engine/
    easywave/
    okada/
    volcano/
    landslide/
    products/
  integrations/
    seiscomp/
    gaps/
    opentopography/
  database/
  docker/
  docs/
  tests/
  scripts/
```

## Current Tonga Mw8.5 Test Scenario

This scenario is now represented in the app as a catalog earthquake source and can be loaded from the operational map.

```text
Latitude: -19.22
Longitude: -173.89
Depth: 12 km
Mw: 8.5
Length: 305.49 km
Width: 101.16 km
Strike: 205
Dip: 45
Rake: 90
Slip: 4.47 m
```

The current M7 map serves Fiji, Tonga, and Vanuatu POIs through local application data and GeoJSON endpoints. Full bathymetry tile download and OpenTopography/GEBCO caching belong in Phase 2.
