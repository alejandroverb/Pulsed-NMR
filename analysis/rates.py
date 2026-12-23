"""1/T1 and 1/T2 against the CuSO4 concentration, with weighted straight-line fits."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

from common import CONCENTRATIONS, FIGURES, load, save


def line(c, intercept, slope):
    return intercept + slope * c


c = np.array(CONCENTRATIONS, float)
series = [("1/T1", r"$1/T_1$", load("t1.json"), "T1_s", "#257de0", "o", "-"),
          ("1/T2", r"$1/T_2$", load("t2.json"), "T2_s", "#d9541e", "s", "--")]
results = {}
fig, axes = plt.subplots(1, 2, figsize=(7, 3))
for key, label, source, field, colour, symbol, style in series:
    T = np.array([source[f"{x}%"][field] for x in CONCENTRATIONS])
    dT = np.array([source[f"{x}%"]["error_s"] for x in CONCENTRATIONS])
    rate, error = 1 / T, dT / T**2
    p, cov = curve_fit(line, c, rate, sigma=error, absolute_sigma=True)
    e = np.sqrt(np.diag(cov))
    results[key] = {"intercept_per_s": p[0], "intercept_error": e[0],
                    "slope_per_s_per_percent": p[1], "slope_error": e[1],
                    "rates_per_s": rate.tolist(), "rate_errors_per_s": error.tolist()}
    print(f"{key} = ({p[0]:.1f} +- {e[0]:.1f}) + ({p[1]:.1f} +- {e[1]:.1f}) C")
    for ax, limit in zip(axes, (8.6, 1.1)):
        k, x = c < limit, np.linspace(0, limit, 50)
        ax.plot(x, line(x, *p), color=colour, ls=style, lw=1)
        ax.errorbar(c[k], rate[k], yerr=error[k], fmt=symbol, ls="", color=colour,
                    mfc=colour if symbol == "o" else "white", ms=4.5, capsize=2, lw=0.8, label=label)
        ax.set_xlim(0, limit)
for ax, title in zip(axes, ("All concentrations", "Zoom on 0 to 1%")):
    ax.set_ylim(0, None)
    ax.set_title(title)
    ax.set_xlabel(r"CuSO$_4$ concentration (%)")
    ax.set_ylabel(r"Relaxation rate (s$^{-1}$)")
    ax.grid(True, color="#e4e4e4", lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(direction="in")
axes[0].legend(frameon=False, loc="upper left")
fig.tight_layout(pad=0.5)
fig.savefig(FIGURES / "rates_vs_concentration.pdf")
save("rates.json", results)
