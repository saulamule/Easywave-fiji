# Suva Nesting Grid System

This profile captures the Suva target area 1 nesting design used for tsunami inundation modelling.

| Region | Longitude | Latitude | Grid size (arc min) | Grid nx/ny | Data | Role |
| --- | --- | --- | ---: | --- | --- | --- |
| R1 | 170/190 | -30/-12 | 1 | 1200/1080 | GEBCO_2023 | Regional propagation |
| R2 | 177/180 | -19.5/-17 | 0.333333 | 540/450 | GEBCO_2023 | Intermediate nesting metadata |
| R3 | 177.5/178.83333 | -18.66667/-17.5 | 0.111111 | 720/630 | GEBCO_2023 | Intermediate nesting metadata |
| R4 | 178.33333/178.5 | -18.25/-18 | 0.037037 | 270/270 | GEBCO_2023 + SRTM 1-arc sec | Coastal/inundation POI stage |

The registered `D:\fiji_20m_dem.zip` asset is the preferred Fiji land-elevation source for future R4-class coastal grids. Before it is used operationally, it must be unpacked, checked for projection and vertical datum, clipped to the target area, merged with GEBCO bathymetry, and exported as a validated modelling grid.

## Operational Use

M8 runs large earthquake scenarios in two automated stages:

1. R1 coarse propagation using the basin grid.
2. R4 coastal/inundation POI extraction using the same Okada source on the high-resolution Suva grid.

This protects the POI summary from the numerical instability that can appear when a very large Mw 9.0 source is forced directly through one coarse workflow. R2 and R3 are recorded in each scenario as the intended intermediate grids. They can be activated once the boundary-condition transfer workflow and the actual R2/R3 grid assets are ready.

## Changing Grids

Update `config/tdss_config.json`:

- `default_nesting_profile` selects the active profile.
- `default_propagation_region` selects the regional model region, normally `R1`.
- `default_inundation_region` selects the coastal POI region, normally `R4`.
- Each region has a `grid_wsl` path for the grid currently used by EasyWave.
- Each region also has an `expected_grid_wsl` path for the final GEBCO/SRTM grid asset.

When adding a new target area, copy the profile structure, give it a new profile id, and add its R1-R4 region boxes, grid spacing, dimensions, and grid paths.
