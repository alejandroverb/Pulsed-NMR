# Pulsed NMR: gyromagnetic ratio and T1

Data and analysis code for the gyromagnetic ratio of the proton and for the
spin–lattice relaxation time T1 of CuSO4 solutions, water, glycerin and an unknown sample.

## How to run

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python gamma.py          # gyromagnetic ratio
python t1_analysis.py    # T1, the line 1/T1 against concentration, the unknown sample
python checks.py         # checks of the T1 fit
python make_figures.py   # the two T1 figures (run t1_analysis.py first)
```

`t1_analysis.py` and `checks.py` take less than a minute each.
`make_figures.py` makes PDF files only if `pdflatex` with the `pgfplots` package is
installed. Without it, it writes only the `.tex` files. The PDF files are already in `figures/`.

## Files

| File | Contents |
|---|---|
| `data/T1_<sample>.xlsx` | Oscilloscope traces of the T1 measurement. One sheet for each delay; the delay is in the sheet name (`DT 50ms`). Columns: time (s), detector voltage (V). |
| `data/gamma.csv` | Resonance frequency and magnetic field of the four readings. |
| `t1_analysis.py` | Signal heights, fits of T1, errors, line and unknown concentration. Writes `results.json`. |
| `checks.py` | Partial reversal, detector response, the line without one point (water or a solution). |
| `gamma.py` | Gyromagnetic ratio. |
| `make_figures.py` | Figures. |

## Method

- The height of the signal is the mean voltage 35–55 µs after the trigger, minus the
  median voltage before the pulse.
- Each sample is fitted with S = A |1 − 2 exp(−t/T1)| + C. This assumes that the 180° pulse
  reverses all the magnetization.
- The error of T1 combines the error of the fit (or the jackknife error, if it is larger)
  with the change of T1 for later time windows.
- All the recordings and all four readings of the magnetic field are used.

## Results

| Sample | T1 (ms) |
|---|---|
| Water | 3430 ± 250 |
| 0.125% | 162 ± 17 |
| 0.25% | 64 ± 3 |
| 0.5% | 26 ± 5 |
| 1% | 11.7 ± 0.8 |
| 2% | 7.0 ± 1.0 |
| 4% | 3.1 ± 0.6 |
| 8% | 1.7 ± 0.5 |
| Unknown | 50 ± 3 |
| Glycerin | 21.1 ± 1.9 |

- 1/T1 = (0.29 ± 0.04) + (64 ± 5) c, in 1/s, with c in % (water is the point at 0%)
- Unknown sample: 0.31 ± 0.03 %
- γ/2π = 42.96 ± 0.50 MHz/T
