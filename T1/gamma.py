"""Proton gyromagnetic ratio from pairs of resonance frequency and magnetic field.

Run: python gamma.py
"""
import csv
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data" / "gamma.csv"
ACCEPTED = 42.577  # MHz/T, free proton (CODATA 2018)


def mean_and_error(values):
    """Mean and standard error of the mean."""
    return values.mean(), values.std(ddof=1) / np.sqrt(len(values))


def main():
    with open(DATA, newline="") as file:
        rows = list(csv.DictReader(file))
    gamma = np.array([float(r["f0_MHz"]) / float(r["B0_T"]) for r in rows])
    # Reading 1 is not used: its field is 4.4% low but the frequency did not change.
    used = np.array([r["used"] == "1" for r in rows])

    print("gamma/2pi (MHz/T)")
    for row, value in zip(rows, gamma):
        print(f"  reading {row['reading']}: {value:.2f}")
    mean, error = mean_and_error(gamma[used])
    print(f"  result: {mean:.2f} +- {error:.2f}  (accepted: {ACCEPTED})")
    print(f"  gamma = ({mean * 2 * np.pi / 100:.4f} +- {error * 2 * np.pi / 100:.4f}) x 10^8 rad/(s T)")
    mean, error = mean_and_error(gamma)
    print(f"  with reading 1: {mean:.1f} +- {error:.1f}")


if __name__ == "__main__":
    main()
