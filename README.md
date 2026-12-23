# Pulsed NMR: data and analysis

Data and analysis code for our pulsed NMR paper (Alejandro Verbitzky Atencio, Ofek Rav Levit, Sara P. Gandelman; Tel Aviv University).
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

## Results

| Sample | T1 (s) | T2 (s) | T2* (s) |
|---|---|---|---|
| Water | not measured | (1.85 ± 0.10)e-1 | (1.5 ± 0.2)e-5 |
| 0.125% | (1.56 ± 0.10)e-1 | (1.13 ± 0.21)e-1 | (1.9 ± 0.2)e-5 |
| 0.25% | (5.96 ± 0.43)e-2 | (5.64 ± 0.17)e-2 | (2.0 ± 0.1)e-5 |
| 0.5% | (2.36 ± 0.38)e-2 | (2.99 ± 0.05)e-2 | (1.8 ± 0.4)e-5 |
| 1% | (1.21 ± 0.10)e-2 | (1.36 ± 0.03)e-2 | (2.5 ± 0.2)e-5 |
| 2% | (7.05 ± 0.60)e-3 | (6.33 ± 0.07)e-3 | (1.8 ± 0.4)e-5 |
| 4% | (3.28 ± 0.56)e-3 | (3.40 ± 0.06)e-3 | (2.2 ± 0.2)e-5 |
| 8% | (1.97 ± 0.15)e-3 | (1.23 ± 0.08)e-3 | (1.5 ± 0.3)e-5 |
| Unknown | (5.16 ± 0.20)e-2 | (4.86 ± 0.54)e-2 | (2.0 ± 0.2)e-5 |
| Glycerin | (2.11 ± 0.07)e-2 | (1.63 ± 0.03)e-3 | (2.8 ± 0.3)e-5 |

Gyromagnetic ratio: γ/2π = 43.0 ± 0.5 MHz/T.

## Code

| File | Description | Input → output |
|---|---|---|
| `analysis/run_all.py` | Runs all the scripts in order. | all of `data/` → everything below |
| `analysis/common.py` | Shared helpers: reading the recordings, the exponential model, plot style. | none |
| `analysis/gyromagnetic.py` | γ/2π = f/B for each reading, and their mean. | `gyromagnetic factor.xlsx` → `results/gyromagnetic.json` |
| `analysis/t1.py` | FID height against delay, fitted with M0·\|1 − 2·exp(−t/T1)\|. | `T1/`, `Unknown T1.xlsx`, `glyc T1.xlsx` → `results/t1.json`, `figures/T1_CuSO4.pdf`, `figures/T1_unknown_glycerin.pdf` |
| `analysis/t2.py` | Echo height against time, fitted with M0·exp(−t/T2) + C. | `T2/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water T2.xlsx` → `results/t2.json`, `figures/T2_all_materials.pdf` |
| `analysis/t2star.py` | FID decay, fitted with A·exp(−t/T2\*) + C. | `T1/`, `Unknown T2.xlsx`, `glyc T2.xlsx`, `water freq.xlsx` → `results/t2star.json`, `figures/T2star_all_materials.pdf` |
| `analysis/rates.py` | 1/T1 and 1/T2 against concentration, with weighted straight-line fits. | `results/t1.json`, `results/t2.json` → `results/rates.json`, `figures/rates_vs_concentration.pdf` |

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

## Analysis choices

* **T1:** the FID height is the maximum between 0.022 and 0.1 ms minus the median after 0.2 ms. The fit is unweighted and uses every measured delay. The detector gives no sign, so the model has an absolute value. The error is the standard error of the fit.
* **T2:** the echo height is the maximum near each expected echo time minus the median voltage before the first pulse. The first 69 echoes are used (74 for water, 29 for glycerin). Split glycerin echoes are represented by the midpoint of their two peaks. The first echoes of the unknown and glycerin were cut off by the oscilloscope range and are included.
* **T2\*:** the fit starts 10 μs after the peak of the FID. For the CuSO4 solutions we used the T1 recordings with the three longest delays, and for water the recordings between 15.373 and 15.375 MHz.
* **Errors of T2 and T2\*:** each of the three recordings is fitted separately. The value is the mean of the three fits and the error is their standard deviation (N − 1).
* **Error of γ:** standard deviation of the four readings divided by √4.
