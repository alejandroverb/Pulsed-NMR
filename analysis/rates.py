"""1/T2 against the CuSO4 concentration, with a weighted straight-line fit."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

from common import CONCENTRATIONS, FIGURES, load, save


def line(c, intercept, slope):
    return intercept + slope * c


c = np.array(CONCENTRATIONS, float)
t2 = load("t2.json")
T = np.array([t2[f"{x}%"]["T2_s"] for x in CONCENTRATIONS])
dT = np.array([t2[f"{x}%"]["error_s"] for x in CONCENTRATIONS])
rate, error = 1 / T, dT / T**2
p, cov = curve_fit(line, c, rate, sigma=error, absolute_sigma=True)
chi2_red = float((((rate - line(c, *p)) / error) ** 2).sum() / (len(c) - 2))
cov = cov * max(1.0, chi2_red)
e = np.sqrt(np.diag(cov))
# concentration of the unknown sample, assuming CuSO4
R, dR = 1 / t2["Unknown"]["T2_s"], t2["Unknown"]["error_s"] / t2["Unknown"]["T2_s"] ** 2
conc = (R - p[0]) / p[1]
dc = np.sqrt(dR**2 + cov[0, 0] + conc**2 * cov[1, 1] + 2 * conc * cov[0, 1]) / p[1]
print(f"unknown, if it is CuSO4: {conc:.2f} +- {dc:.2f} %")
save("rates.json", {"1/T2": {
    "intercept_per_s": p[0], "intercept_error": e[0],
    "slope_per_s_per_percent": p[1], "slope_error": e[1], "reduced_chi_squared": chi2_red,
    "rates_per_s": rate.tolist(), "rate_errors_per_s": error.tolist()},
    "unknown_if_CuSO4_percent": {"value": conc, "error": dc}})
print(f"1/T2 = ({p[0]:.1f} +- {e[0]:.1f}) + ({p[1]:.1f} +- {e[1]:.1f}) C, reduced chi^2 = {chi2_red:.1f}")

fig, axes = plt.subplots(1, 2, figsize=(7, 3))
for ax, limit, title in zip(axes, (8.6, 1.1), ("All concentrations", "Zoom on 0 to 1%")):
    k, x = c < limit, np.linspace(0, limit, 50)
    ax.plot(x, line(x, *p), color="#d9541e", ls="--", lw=1,
            label=rf"Linear fit, $\chi^2_{{\mathrm{{red}}}}={chi2_red:.1f}$")
    ax.errorbar(c[k], rate[k], yerr=error[k], fmt="s", ls="", color="#d9541e", mfc="white",
                ms=4.5, capsize=2, lw=0.8, label=r"$1/T_2$")
    ax.set_xlim(0, limit)
    ax.set_ylim(0, None)
    ax.set_title(title)
    ax.set_xlabel(r"CuSO$_4$ concentration (%)")
    ax.set_ylabel(r"Relaxation rate $1/T_2$ (s$^{-1}$)")
    ax.grid(True, color="#e4e4e4", lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(direction="in")
axes[0].legend(frameon=False, loc="upper left")
fig.tight_layout(pad=0.5)
fig.savefig(FIGURES / "rate_T2_vs_concentration.pdf")
