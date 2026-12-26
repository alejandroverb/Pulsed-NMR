# Pulsed NMR: data and analysis

Data and analysis code for our pulsed NMR paper (Alejandro Verbitzky Atencio, Ofek Rav Levit).
We measured the gyromagnetic ratio of the proton and the relaxation times T2 and T2* of seven copper sulfate (CuSO4) solutions, water, glycerin and one unknown sample.
T2 was measured from echo trains (with the Meiboom-Gill setting on) and T2* from the free induction decay (FID).
The scripts below produce the fitted values and the graphs from the raw oscilloscope recordings, which the scripts only read.

## How to run

```bash
pip install -r requirements.txt
python3 analysis/run_all.py
```

This takes about one minute. The numbers are written to `results/` (JSON) and the graphs to `figures/` (PDF).
Each script can also be run on its own; `rates.py` needs the output of `t2.py`.

## Code

| File | Description | Input → output |
|---|---|---|
| `analysis/run_all.py` | Runs all the scripts in order. | all of `data/` → everything below |
| `analysis/common.py` | Shared helpers: reading the recordings, the exponential model, plot style. | none |
| `analysis/gyromagnetic.py` | γ/2π = f/B for each reading, and their mean. | `gyromagnetic factor.xlsx` → `results/gyromagnetic.json` |
| `analysis/t2.py` | Echo height against time, fitted with M0·exp(−t/T2) + C. | `T2/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water T2.xlsx` → `results/t2.json`, `figures/T2_all_materials.pdf` |
| `analysis/t2star.py` | FID decay, fitted with A·exp(−t/T2\*) + C. | `T2star/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water freq.xlsx` → `results/t2star.json`, `figures/T2star_all_materials.pdf` |
| `analysis/rates.py` | 1/T2 against concentration, with a weighted straight-line fit. | `results/t2.json` → `results/rates.json`, `figures/rate_T2_vs_concentration.pdf` |

## Data

All recordings are Excel files exported from the oscilloscope, with one recording per sheet: time in seconds, then voltage in volts.
In the file names `0.125_`, `0.25_` and so on are the CuSO4 concentrations in %.

| Path | Content |
|---|---|
| `data/T2/<c>_ DT <delay> N 70.xlsx` | Echo trains of the CuSO4 solutions, three repeats each. |
| `data/Unknown T2.xlsx`, `data/glyc T2.xlsx` | Echo trains (three repeats) and FID recordings for T2\* (sheets with `star` in the name). |
| `data/T2star/<c>_ FID.xlsx` | FIDs of the CuSO4 solutions, three recordings each. Each FID was recorded after a 180° pulse, a long delay and a 90° pulse; the sheet name gives the delay (`DT ... ms`). |
| `data/water T2.xlsx` | Echo trains of water, three repeats. |
| `data/water freq.xlsx`, `data/glyc freq.xlsx`, `data/Unknown freq.xlsx` | FIDs at several frequencies; the sheet name is the frequency in MHz. Columns: time, detector, mixer. Only the water file is used in the analysis (T2\* of water). |
| `data/gyromagnetic factor.xlsx` | Resonance frequency (MHz) and magnetic field (kG). |

The file `T2/4_ DT 0.04ms N 70.xlsx` says 0.04 ms, but the echoes in it are 0.1 ms apart, so we used τ = 0.05 ms.

## What we used to get each quantity

**Software:** Python 3 with `openpyxl` (reading the Excel files), `numpy` (calculations), `scipy` (`curve_fit` for the least-squares fits, `find_peaks` for the split echoes of glycerin) and `matplotlib` (graphs).

| Quantity | Measurement | Model |
|---|---|---|
| γ | resonance frequency f and magnetic field B | γ/2π = f/B |
| T2 | 90° pulse, then a train of 180° pulses, with the Meiboom-Gill setting on | M0·exp(−t/T2) + C |
| T2\* | decay of the FID after a 90° pulse | A·exp(−t/T2\*) + C |
| 1/T2 against concentration | the fitted T2 of the CuSO4 solutions | straight line a + b·C |

**T2**
1. Baseline = median voltage before the first pulse.
2. Echo height = maximum near each expected echo time, minus the baseline. In glycerin some echoes are split in two, and we take the midpoint of the two peaks.
3. Fit each of the three repeats separately, using the first 69 echoes (74 for water, 29 for glycerin). The first echoes of the unknown and glycerin were cut off by the oscilloscope range and are included.
4. Value: mean of the three fits. Error: their standard deviation (N − 1).

**T2\***
1. Recordings used: for the CuSO4 solutions, the files in `data/T2star`, using only the points from t = 0 on; for the unknown and glycerin, the `star` sheets; for water, the frequency recordings between 15.373 and 15.375 MHz.
2. Fit each recording separately, starting 10 μs after the peak of the FID.
3. Value and error: as for T2.

**Gyromagnetic ratio**
1. Calculate f/B for each of the four readings.
2. Value: mean. Error: standard deviation divided by √4.

**Relaxation rate**
1. Calculate 1/T2, with the error Δ(1/T2) = ΔT2/T2².
2. Fit a straight line, weighted by these errors. The points scatter more than their errors, so the errors of the fit are multiplied by the square root of the reduced χ².
