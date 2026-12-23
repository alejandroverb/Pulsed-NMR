"""T1 from inversion recovery: FID height against delay, fitted with M0 |1 - 2 exp(-t/T1)|."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

from common import STYLE, finish, legend_entry, load_t1, marker, save


def model(t, m0, t1):
    return m0 * np.abs(1 - 2 * np.exp(-t / t1))


def fid_height(t, v):
    """Maximum of the FID (0.022-0.1 ms) minus the baseline (median after 0.2 ms), in mV."""
    window = (t > 0.022) & (t < 0.1)
    return v[window].max() - np.median(v[t > 0.2])


def fit(x, y):
    """Unweighted least squares; many starting values, because |...| has local minima."""
    best = None
    for start in np.geomspace(x.min() / 2, x.max() * 1.5, 60):
        try:
            p, cov = curve_fit(model, x, y, p0=[y.max(), start], maxfev=5000)
        except RuntimeError:
            continue
        chi = ((y - model(x, *p)) ** 2).sum()
        if min(p) > 0 and (best is None or chi < best[2] - 1e-9):
            best = p, np.sqrt(np.diag(cov)), chi
    return best[:2]


data = load_t1()
results = {}
groups = [("T1_CuSO4.pdf", [n for n in data if n.endswith("%")], r"$T_1$ fits for all concentrations", 0),
          ("T1_unknown_glycerin.pdf", ["Unknown", "Glycerin"], r"$T_1$ fits for the unknown and glycerin", -8)]
for filename, names, title, bottom in groups:
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for name in names:
        x = np.array([run[0] for run in data[name]])
        y = np.array([fid_height(t, v) for _, t, v in data[name]])
        p, e = fit(x, y)
        results[name] = {"T1_s": p[1] / 1e3, "error_s": e[1] / 1e3, "M0_mV": p[0],
                         "delays_ms": x.tolist(), "heights_mV": y.tolist()}
        print(f"{name:9s} T1 = {p[1]:.3f} +- {e[1]:.3f} ms")
        curve = np.geomspace(x.min() * 0.8, x.max() * 1.2, 1500)
        ax.plot(curve / 1e3, model(curve, *p), color=STYLE[name][0], ls=STYLE[name][3], lw=1)
        ax.plot(x / 1e3, y, **marker(name, 4.6))
        legend_entry(ax, name, p[1] / 1e3, e[1] / 1e3)
    ax.set_xscale("log")
    ax.set_ylim(bottom, None)
    ax.set_xlabel("Delay between the pulses (s)")
    ax.set_ylabel("FID height (mV)")
    ax.set_title(title)
    finish(fig, ax, r"$T_1$", filename)
save("t1.json", results)
