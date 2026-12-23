# Pulsed NMR: data and analysis

Data and analysis code for our pulsed NMR paper (Alejandro Verbitzky Atencio, Ofek Rav Levit).
We measured the gyromagnetic ratio of the proton and the relaxation times T1, T2 and T2* of seven copper sulfate (CuSO4) solutions, water, glycerin and one unknown sample.
T1 was measured by inversion recovery, T2 from echo trains (with the Meiboom-Gill setting on) and T2* from the free induction decay (FID).
Every fitted value and every data graph in the paper is produced by the scripts below from the raw oscilloscope recordings, which the scripts only read.

## How to run

```bash
pip install -r requirements.txt
python3 analysis/run_all.py
```

This takes about one minute. The numbers are written to `results/` (JSON) and the graphs to `figures/` (PDF).
Each script can also be run on its own; `rates.py` needs the output of `t1.py` and `t2.py`.

## Code

| File | Description | Input → output |
|---|---|---|
| `analysis/run_all.py` | Runs all the scripts in order. | all of `data/` → everything below |
| `analysis/common.py` | Shared helpers: reading the recordings, the exponential model, plot style. | none |
| `analysis/gyromagnetic.py` | γ/2π = f/B for each reading, and their mean. | `gyromagnetic factor.xlsx` → `results/gyromagnetic.json` |
| `analysis/t1.py` | FID height against delay, fitted with M0·\|1 − 2·exp(−t/T1)\|. | `T1/`, `Unknown T1.xlsx`, `glyc T1.xlsx` → `results/t1.json`, `figures/T1_CuSO4.pdf`, `figures/T1_unknown_glycerin.pdf` |
| `analysis/t2.py` | Echo height against time, fitted with M0·exp(−t/T2) + C. | `T2/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water T2.xlsx` → `results/t2.json`, `figures/T2_all_materials.pdf` |
| `analysis/t2star.py` | FID decay, fitted with A·exp(−t/T2\*) + C. | `T1/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water freq.xlsx` → `results/t2star.json`, `figures/T2star_all_materials.pdf` |
| `analysis/rates.py` | 1/T1 and 1/T2 against concentration, with weighted straight-line fits. | `results/t1.json`, `results/t2.json` → `results/rates.json`, `figures/rates_vs_concentration.pdf`, `figures/rate_T2_vs_concentration.pdf` |

## Data

All recordings are Excel files exported from the oscilloscope, with one recording per sheet: time in seconds, then voltage in volts.
In the file names `0.125_`, `0.25_` and so on are the CuSO4 concentrations in %.

| Path | Content |
|---|---|
| `data/T1/<c>_ T1.xlsx` | T1 of the CuSO4 solutions. The sheet name gives the delay between the pulses (`DT ... ms`). |
| `data/Unknown T1.xlsx`, `data/glyc T1.xlsx` | T1 of the unknown sample and glycerin. |
| `data/T2/<c>_ DT <delay> N 70.xlsx` | Echo trains of the CuSO4 solutions, three repeats each. |
| `data/Unknown T2.xlsx`, `data/glyc T2.xlsx` | Echo trains (three repeats) and FID recordings for T2\* (sheets with `star` in the name). |
| `data/water T2.xlsx` | Echo trains of water, three repeats. |
| `data/water freq.xlsx`, `data/glyc freq.xlsx`, `data/Unknown freq.xlsx` | FIDs at several frequencies; the sheet name is the frequency in MHz. Columns: time, detector, mixer. Only the water file is used in the analysis (T2\* of water). |
| `data/gyromagnetic factor.xlsx` | Resonance frequency (MHz) and magnetic field (kG). |

The file `T2/4_ DT 0.04ms N 70.xlsx` says 0.04 ms, but the echoes in it are 0.1 ms apart, so we used τ = 0.05 ms.

## What we used to get each quantity

**Software:** Python 3 with `openpyxl` (reading the Excel files), `numpy` (calculations), `scipy` (`curve_fit` for the least-squares fits, `find_peaks` for the split echoes of glycerin) and `matplotlib` (graphs).

| Quantity | Measurement | Model |
|---|---|---|
| γ | resonance frequency f and magnetic field B | γ/2π = f/B |
| T1 | 180° pulse, delay t, 90° pulse; the delay is changed | M0·\|1 − 2·exp(−t/T1)\| |
| T2 | 90° pulse, then a train of 180° pulses, with the Meiboom-Gill setting on | M0·exp(−t/T2) + C |
| T2\* | decay of the FID after a 90° pulse | A·exp(−t/T2\*) + C |
| 1/T1 and 1/T2 against concentration | the fitted T1 and T2 of the CuSO4 solutions | straight line a + b·C |

**T1**
1. Keep only the points from t = 0 on.
2. FID height = maximum between 0.022 and 0.1 ms, minus the baseline (median after 0.2 ms).
3. Fit the height against the delay with unweighted least squares, using every measured delay. The model has an absolute value because the detector gives no sign.
4. Error: standard error of the fit.

**T2**
1. Baseline = median voltage before the first pulse.
2. Echo height = maximum near each expected echo time, minus the baseline. In glycerin some echoes are split in two, and we take the midpoint of the two peaks.
3. Fit each of the three repeats separately, using the first 69 echoes (74 for water, 29 for glycerin). The first echoes of the unknown and glycerin were cut off by the oscilloscope range and are included.
4. Value: mean of the three fits. Error: their standard deviation (N − 1).

**T2\***
1. Recordings used: for the CuSO4 solutions, the T1 recordings with the three longest delays; for the unknown and glycerin, the `star` sheets; for water, the frequency recordings between 15.373 and 15.375 MHz.
2. Fit each recording separately, starting 10 μs after the peak of the FID.
3. Value and error: as for T2.

**Gyromagnetic ratio**
1. Calculate f/B for each of the four readings.
2. Value: mean. Error: standard deviation divided by √4.

**Relaxation rates**
1. Calculate 1/T, with the error Δ(1/T) = ΔT/T².
2. Fit a straight line, weighted by these errors.
