"""Gyromagnetic ratio from the resonance frequency and the magnetic field."""
import numpy as np
import openpyxl

from common import DATA, save

sheet = openpyxl.load_workbook(DATA / "gyromagnetic factor.xlsx", data_only=True).worksheets[0]
rows = [r[:2] for r in sheet.iter_rows(min_row=2, values_only=True) if isinstance(r[0], (int, float))]
f, B = np.array(rows, float).T        # MHz, kG
ratio = f / (B * 0.1)                 # gamma / 2 pi in MHz/T
mean, error = ratio.mean(), ratio.std(ddof=1) / np.sqrt(len(ratio))
save("gyromagnetic.json", {
    "gamma_over_2pi_MHz_per_T": {"value": mean, "error": error, "readings": ratio.tolist()},
    "mean_frequency_MHz": f.mean(), "mean_field_T": (B * 0.1).mean(),
    "error": "standard deviation / sqrt(N)"})
print(f"gamma/2pi = {mean:.2f} +- {error:.2f} MHz/T  ({len(ratio)} readings)")
