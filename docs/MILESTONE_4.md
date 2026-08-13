# Fiji NTWC TDSS Milestone 4

Milestone 4 adds the first operational integration layer around the working TDSS dashboard:

- GAPS-safe default port: **8118**.
- SeisComP import scaffold for copied or sample event parameters.
- SeisComP-to-Okada run folder creation.
- Operational health page with port plan and configured paths.
- Product and EasyWave progress monitoring retained from M3.
- WSL runner generation for the verified Okada → EasyWave workflow.

## Run

```bash
cd /mnt/c/Users/saula.mule/Downloads
unzip Fiji_NTWC_TDSS_M4_SeisComP_Health.zip -d FJ_TDSS_M4
cd FJ_TDSS_M4
docker compose build
docker compose up -d
```

Open:

```text
http://localhost:8118
```

## SeisComP import

Use:

```text
http://localhost:8118/seiscomp
```

Paste event parameters from SeisComP/GAPS/scolv or create a sample event. TDSS creates a run folder and a WSL script:

```bash
cd /mnt/c/Users/saula.mule/Downloads/FJ_TDSS_M4
bash runs/<RUN_ID>/run_in_wsl.sh
```

## Health

Use:

```text
http://localhost:8118/health
```

GAPS remains on port 8080. TDSS M4 uses 8118.
