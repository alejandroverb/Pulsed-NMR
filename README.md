# Pulsed NMR: data and analysis

Alejandro Verbitzky Atencio, Ofek Rav Levit

Measurement of the gyromagnetic ratio of the proton and of the relaxation times T1, T2 and T2* in copper sulfate (CuSO4) solutions, water, glycerin and an unknown sample.

## Equipment

- TeachSpin PS1-A pulsed NMR spectrometer with a permanent magnet (about 0.36 T)
- Agilent DSO1022A oscilloscope: channel 1 = detector, channel 2 = mixer
- Samples: CuSO4 in water (0.125, 0.25, 0.5, 1, 2, 4 and 8%), water, glycerin, unknown sample

## Measurement

**Pulse lengths**
1. 90° pulse: change the length until the signal after the pulse is largest.
2. 180° pulse: change the length until the signal after the pulse is close to zero.

**Gyromagnetic ratio**
1. Find the resonance frequency (about 15.37 MHz).
2. Measure the magnetic field.
3. Repeat at different places in the magnet.

**T1**
1. Send a 180° pulse and then a 90° pulse after a delay.
2. Record the FID from the detector, once for each delay.

The delays, data and code of T1 are in the [`T1`](T1) folder.

**T2**
1. Turn on the Meiboom-Gill (M-G) setting.
2. Send a 90° pulse and then a train of 180° pulses, the first one after a time τ.
3. Record the echoes from the detector. Repeat three times for each sample.

| Sample | τ (ms) | Pulses |
|---|---|---|
| Water | 3.2 | 90 |
| 0.125% | 2 | 70 |
| 0.25% | 1 | 70 |
| 0.5% | 0.7 | 70 |
| 1% | 0.3 | 70 |
| 2% | 0.1 | 70 |
| 4% | 0.05 | 70 |
| 8% | 0.04 | 70 |
| Unknown | 1 | 70 |
| Glycerin | 0.2 | 70 |

**T2\***
1. Record the FID after a 90° pulse from the detector, three recordings for each sample.
2. For the CuSO4 solutions, the 90° pulse comes after a 180° pulse and a long delay (`DT` in the sheet name).

## Data

Each sheet is one recording: time (s), channel 1 (V) and, in the `freq` files, channel 2 (V).

| File | Content |
|---|---|
| `data/T2/<concentration>_ DT <delay> N 70.xlsx` | Echo trains of the CuSO4 solutions (the 4% file is named 0.04 ms; its τ is 0.05 ms) |
| `data/T2star/<concentration>_ FID.xlsx` | FIDs of the CuSO4 solutions |
| `data/water T2.xlsx` | Echo trains of water |
| `data/Unknown T2.xlsx`, `data/glyc T2.xlsx` | Echo trains, and FIDs in the `star` sheets |
| `data/water freq.xlsx`, `data/glyc freq.xlsx`, `data/Unknown freq.xlsx` | FIDs at different frequencies (sheet name in MHz) |
| `data/gyromagnetic factor.xlsx` | Resonance frequency (MHz) and magnetic field (kG) |

## Analysis

```bash
pip install -r requirements.txt
python3 analysis/run_all.py
```

| Script | Calculation | Input | Output |
|---|---|---|---|
| `gyromagnetic.py` | γ/2π = f/B | `gyromagnetic factor.xlsx` | `gyromagnetic.json` |
| `t2.py` | Fit of M0·exp(−t/T2) + C to the echo heights | `T2/`, `water T2.xlsx`, `Unknown T2.xlsx`, `glyc T2.xlsx` | `t2.json`, `T2_all_materials.pdf` |
| `t2star.py` | Fit of A·exp(−t/T2\*) + C to the FID | `T2star/`, `water freq.xlsx`, `Unknown T2.xlsx`, `glyc T2.xlsx` | `t2star.json`, `T2star_all_materials.pdf` |
| `rates.py` | Straight-line fit of 1/T2 against concentration | `t2.json` | `rates.json`, `rate_T2_vs_concentration.pdf` |
| `field_variation.py` | ΔB from 1/T2\* = 1/T2 + γ·ΔB | `gyromagnetic.json`, `t2.json`, `t2star.json` | `field_variation.json` |
| `fit_quality.py` | χ²_red and fit errors of T2 and T2\*, and the 1/T2 line without the 8% solution | same as `t2.py` and `t2star.py` | `fit_quality.json` |
| `common.py` | Functions shared by the scripts | | |

**T2:** the echo height is the maximum of the echo minus the median voltage before the first pulse. For a split echo (glycerin), it is the midpoint of the two peaks. The fit uses the first 69 echoes (74 for water, 29 for glycerin).

**T2\*:** the fit starts 10 μs after the peak of the FID. For water, the recordings between 15.373 and 15.375 MHz are used.

**Errors:** T2 and T2\* are the mean of three separate fits. The error of T2 is the standard deviation of the three fits, or the error of one fit if it is larger. The error of T2\* is the standard deviation. The error of γ is the standard deviation divided by √4. The line is weighted by the errors of 1/T2, and the errors of its slope and intercept are multiplied by √χ²_red.

**χ²_red:** the error of each point is the noise, which is the standard deviation of the voltage before the first pulse (T2) or more than 120 μs after the peak of the FID (T2\*).
