# Fiji NTWC TDSS Milestone 2

Milestone 2 converts the dashboard into a GAPS-safe TDSS service on port 8088 and creates WSL-ready run folders for the verified Okada -> EasyWave workflow.

## Key changes

- Uses port 8088 so GAPS can remain on port 8080.
- Creates run folders under `runs/`.
- Generates `run_in_wsl.sh` and `run_from_windows.bat` for each scenario.
- Uses the full v5 EasyWave, Okada and POI post-processing scripts under `engine/`.
- Detects completed EasyWave outputs when `eWave.2D.sshmax` and `eWave.poi.summary` appear.

## Recommended workflow

1. Open TDSS at `http://localhost:8088`.
2. Create an Okada scenario.
3. Copy the command shown on the run page.
4. Execute it in WSL.
5. Refresh the run page.

## Next milestone

Milestone 3 should add automatic execution through a local WSL agent or API service, so operators do not need to copy/paste the WSL command.
