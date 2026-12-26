"""Variation of the magnetic field across the sample, from 1/T2* = 1/T2 + gamma * dB."""
import numpy as np

from common import load, mean_sd, save

GAMMA = 2.675e8  # rad / (s T)

t2, t2star, field = load("t2.json"), load("t2star.json"), load("gyromagnetic.json")["mean_field_T"]
dB = {name: (1 / t2star[name]["T2star_s"] - 1 / t2[name]["T2_s"]) / GAMMA for name in t2star}
mean, sd = mean_sd(list(dB.values()))
save("field_variation.json", {"dB_T": mean, "error_T": sd, "relative_to_field": mean / field,
                              "samples_T": dB, "error": "standard deviation of the 10 samples"})
print(f"dB = {mean * 1e3:.2f} +- {sd * 1e3:.2f} mT, {100 * mean / field:.2f} % of the field")
