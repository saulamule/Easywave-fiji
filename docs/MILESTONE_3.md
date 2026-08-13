# Fiji NTWC TDSS Milestone 3

Milestone 3 adds operational workflow features on top of M2:

- GAPS-safe default port: 8108.
- Scenario Library page with earthquake/historical and SATREPS volcano screening shortcuts.
- Scenario type field for earthquake, volcano, historical, and landslide placeholder sources.
- File-based EasyWave progress monitor using generated `eWave.2D.*.ssh` files.
- Product readiness panel for source grid, sshmax, POI series, POI summary, logs, video, and bulletin draft.
- Improved run page and product overview page.

## Running

```bash
cd /mnt/c/Users/saula.mule/Downloads
unzip Fiji_NTWC_TDSS_M3_Scenario_Product_Monitor.zip -d FJ_TDSS_M3
cd FJ_TDSS_M3
docker compose build
docker compose up -d
```

Open:

```text
http://localhost:8108
```

## Starting a model run

Create a scenario from the web interface, then run the WSL command shown on the run page:

```bash
cd /mnt/c/Users/saula.mule/Downloads/FJ_TDSS_M3
bash runs/<RUN_ID>/run_in_wsl.sh
```

Refresh the run page during execution. Progress is inferred from EasyWave SSH files.

## Important

This still runs EasyWave in WSL, not inside Docker. Docker hosts the TDSS dashboard and prepares WSL-ready run folders.
