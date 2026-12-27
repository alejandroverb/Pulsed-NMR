"""Reduced chi squared of the T2 and T2* fits, fit errors, and the 1/T2 line with the larger errors."""
import numpy as np
from scipy.optimize import curve_fit

from common import CONCENTRATIONS, decay, save
from t2 import BOUNDS, TIMING, echo_heights, glycerin_heights, trains
from t2star import SEARCH_FROM, fids


def reduced_chi2(x, y, p, noise):
    return float((((y - decay(x, *p)) / noise) ** 2).sum() / (len(x) - 3))


def fit_t2(x, y, guess):
    p, cov = curve_fit(decay, x, y, p0=guess, bounds=BOUNDS)
    return p, float(np.sqrt(cov[1, 1]))


results = {}
for name, (start, spacing, count) in TIMING.items():
    glycerin = name == "Glycerin"
    measure = glycerin_heights if glycerin else echo_heights
    guess = [500, 2, 5] if glycerin else [200, count * spacing / 3, 1]
    chi, times, errors, uncut = [], [], [], []
    for t, v in trains[name]:
        x, y = measure(t, v, start, spacing, count)
        noise = v[t < (-1 if glycerin else start - 2 * spacing)].std(ddof=1)
        p, e = fit_t2(x, y, guess)
        chi.append(reduced_chi2(x, y, p, noise))
        times.append(p[1])
        errors.append(e)
        if name in ("Unknown", "Glycerin"):
            half = 0.17 if glycerin else 0.2
            tops = [v[np.abs(t - start - k * spacing) < half].max() for k in range(1, count + 1)]
            below = np.array(tops) < v.max() - 1
            uncut.append(fit_t2(x[below], y[below], guess)[0][1])
    results[name] = {"T2_s": np.mean(times) / 1e3, "T2_standard_deviation_s": np.std(times, ddof=1) / 1e3,
                     "T2_fit_error_s": np.mean(errors) / 1e3, "T2_reduced_chi2": np.mean(chi)}
    if uncut:
        results[name]["T2_without_cut_echoes_s"] = np.mean(uncut) / 1e3

    star, shifts = [], {5: [], 10: [], 15: []}
    for t, v in fids[name]:
        window = (t > SEARCH_FROM.get(name, 0.022)) & (t < 0.1)
        peak, height = t[window][v[window].argmax()], v[window].max()
        end = min(peak + 0.35, 0.195 if name == "Water" else np.inf)
        noise = v[(t > peak + 0.12) & (t < end)].std(ddof=1)
        for first in shifts:
            m = (t > peak + first / 1e3) & (t < end)
            p, _ = curve_fit(decay, t[m] - peak, v[m], p0=[height, 0.03, 15])
            shifts[first].append(p[1] / 1e3)
            if first == 10:
                star.append(reduced_chi2(t[m] - peak, v[m], p, noise))
    results[name]["T2star_reduced_chi2"] = np.mean(star)
    results[name]["T2star_by_fit_start_s"] = {f"{k} us": np.mean(q) for k, q in shifts.items()}
    r = results[name]
    print(f"{name:9s} chi2: T2 {r['T2_reduced_chi2']:.1f}, T2* {r['T2star_reduced_chi2']:.1f}")

c = np.array(CONCENTRATIONS, float)
rows = [results[f"{x}%"] for x in CONCENTRATIONS]
T = np.array([r["T2_s"] for r in rows])
rate = 1 / T
error = np.array([max(r["T2_standard_deviation_s"], r["T2_fit_error_s"]) for r in rows]) / T**2
results["line_with_larger_errors"] = {}
for label, m in (("all", c > 0), ("without 8%", c < 8)):
    p, cov = curve_fit(lambda x, a, b: a + b * x, c[m], rate[m], sigma=error[m], absolute_sigma=True)
    chi = (((rate[m] - p[0] - p[1] * c[m]) / error[m]) ** 2).sum() / (m.sum() - 2)
    results["line_with_larger_errors"][label] = {
        "slope": p[1], "slope_error": np.sqrt(cov[1, 1]), "intercept": p[0],
        "intercept_error": np.sqrt(cov[0, 0]), "reduced_chi2": chi}
    print(f"1/T2 line, larger errors, {label}: slope {p[1]:.1f}, chi2 {chi:.1f}")
save("fit_quality.json", results)
