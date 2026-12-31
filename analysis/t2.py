"""T2 from the echo trains: echo height against time, fitted with M0 exp(-t/T2) + C."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit
from scipy.signal import find_peaks

from common import STYLE, decay, finish, legend_entry, load_t2, marker, mean_sd, save

# sample: (time of the first pulse, echo spacing 2 tau, number of echoes used), times in ms
TIMING = {"Water": (-3.2, 6.4, 74), "0.125%": (-2, 4.0, 69), "0.25%": (-1, 2.0, 69),
          "Unknown": (-1, 2.0, 69), "0.5%": (-0.7, 1.4, 69), "1%": (-0.3, 0.6, 69),
          "2%": (-0.08, 0.2, 69), "4%": (-0.03, 0.1, 69), "Glycerin": (-0.18, 0.4, 29),
          "8%": (-0.02, 0.08, 69)}
BOUNDS = ([0, 0, 0], np.inf)


def echo_heights(t, v, start, spacing, count):
    """Highest voltage near each expected echo, minus the median voltage before the first pulse."""
    baseline = np.median(v[t < start - 2 * spacing])
    x = np.arange(1, count + 1) * spacing
    half = min(0.25 * spacing, 0.2)
    return x, np.array([v[np.abs(t - start - xi) < half].max() - baseline for xi in x])


def glycerin_heights(t, v, start, spacing, count):
    """Height of the glycerin echoes; for a split echo, the midpoint of its two peaks."""
    baseline = np.median(v[t < -1])
    dt = t[1] - t[0]
    n = max(3, int(round(0.02 / dt)) | 1)
    smooth = np.convolve(v, np.ones(n) / n, "same")
    x, y = [], []
    for k in range(1, count + 1):
        w = np.where(np.abs(t - start - k * spacing) < 0.17)[0]
        peaks, _ = find_peaks(smooth[w], prominence=6, distance=max(1, int(0.05 / dt)))
        peaks = w[peaks] if len(peaks) else np.array([w[smooth[w].argmax()]])
        peaks = peaks[np.argsort(-smooth[peaks])][:2]
        if len(peaks) == 2 and smooth[peaks[1]] - baseline < 0.5 * (smooth[peaks[0]] - baseline):
            peaks = peaks[:1]
        tops = [v[max(0, i - n // 2): i + n // 2 + 1].max() for i in peaks]
        x.append(t[peaks].mean() - start)
        y.append(np.mean(tops) - baseline)
    return np.array(x), np.array(y)


trains, _ = load_t2()
results = {}
fig, ax = plt.subplots(figsize=(7, 3.9))
for name, (start, spacing, count) in TIMING.items():
    measure = glycerin_heights if name == "Glycerin" else echo_heights
    guess = [500, 2, 5] if name == "Glycerin" else [200, count * spacing / 3, 1]
    repeats = [measure(t, v, start, spacing, count) for t, v in trains[name]]
    fits = [curve_fit(decay, x, y, p0=guess, bounds=BOUNDS) for x, y in repeats]
    t2 = [p[1] for p, _ in fits]
    value, sd = mean_sd(t2)
    fit_error = float(np.mean([np.sqrt(cov[1, 1]) for _, cov in fits]))
    error = max(sd, fit_error)
    results[name] = {"T2_s": value / 1e3, "error_s": error / 1e3,
                     "standard_deviation_s": sd / 1e3, "fit_error_s": fit_error / 1e3,
                     "repeats_s": [q / 1e3 for q in t2],
                     "tau_ms": spacing / 2, "echoes_used": count}
    print(f"{name:9s} T2 = {value:.3f} +- {error:.3f} ms")

    # average of the three repeats for the graph
    x, y = np.mean([r[0] for r in repeats], 0), np.mean([r[1] for r in repeats], 0)
    p, _ = curve_fit(decay, x, y, p0=guess, bounds=BOUNDS)
    scale = p[0] + p[2]
    curve = np.geomspace(x[0] * 0.8, x[-1], 300)
    ax.plot(curve / 1e3, decay(curve, *p) / scale, color=STYLE[name][0], ls=STYLE[name][3], lw=1, zorder=2)
    ax.plot(x / 1e3, y / scale, zorder=3, **marker(name))
    legend_entry(ax, name, value / 1e3, error / 1e3)
ax.set_xscale("log")
ax.set_xlim(6e-5, 0.6)
ax.set_ylim(0, 1.15)
ax.set_xlabel("Time after the first pulse (s)")
ax.set_ylabel(r"Echo height / $M(0)$")
ax.set_title(r"$T_2$ decay for all materials")
finish(fig, ax, r"$T_2$", "T2_all_materials.pdf")
save("t2.json", results)
