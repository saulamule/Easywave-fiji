# POI Wave Summary

ETA and max-wave values come from EasyWave's `eWave.poi.summary`.
Peak values come from the full `eWave.poi.ssh` time series where available.
**These are modelled offshore/near-coast wave signals — not land inundation depth.**

> ⚠️ **3 POI(s) show non-finite values (inf/nan).**
> Likely cause: the wave had not reached those points within the simulation
> duration, or the model became unstable at a very shallow cell.
> See the `note` column in the CSV for details per POI.
> **Fix:** increase `--duration-min` (e.g. to 360 or 480) and rerun.

| POI | ETA min | Max wave m | Peak abs m | Peak time min | Depth m | Dist km | Note |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SUVA | 65.77 | 0 |  |  | 466.0 | 0.192 |  |
| LAUTOKA | 74 | 0 |  |  | 28.0 | 0.141 |  |
| SIGATOKA | 67.72 | 0 |  |  | 1720.0 | 0.320 |  |
| LABASA | 71.73 | 0 |  |  | 10.0 | 4.831 |  |
| LEVUKA | 66.23 | 0 |  |  | 10.0 | 1.027 |  |
| VANUABALAVU | 59.12 | 0 |  |  | 10.0 | 0.963 |  |
| ONOILAU | 40.1 | 0 |  |  | 684.0 | 0.258 |  |
| NUKUALOFA | 23.92 | 0.02 |  |  | 10.0 | 0.826 |  |
| NEIAFU | 0.07 |  |  |  | 10.0 | 0.617 | ⚠️ inf/nan |
| PANGAI | 2.02 |  |  |  | 10.0 | 0.319 | ⚠️ inf/nan |
| NIUATOPUTAPU | 30.78 |  |  |  | 10.0 | 0.709 | ⚠️ inf/nan |
| EUA | 13.73 | 0.184 |  |  | 14.0 | 2.923 |  |
