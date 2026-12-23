"""T2* from the decay of the FID, fitted with A exp(-t/T2*) + C from 10 us after the peak."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

from common import DATA, STYLE, decay, finish, legend_entry, load_t1, load_t2, marker, mean_sd, read_sheets, save

# CuSO4: the three longest delays of the T1 measurement. Unknown and glycerin: the "star" sheets.
# Water: the frequency recordings close to resonance (sheet name = frequency in MHz).
fids = {name: [(t, v) for _, t, v in runs[-3:]] for name, runs in load_t1().items() if name.endswith("%")}
_, separate = load_t2()
fids["Unknown"], fids["Glycerin"] = separate["Unknown"], separate["Glycerin"]
water = {float(title): d for title, d in read_sheets(DATA / "water freq.xlsx", 3).items()}
fids["Water"] = [(water[f][:, 0] * 1e3, water[f][:, 1] * 1e3) for f in sorted(water) if f > 15.37]

SEARCH_FROM = {"Water": 0.016, "Unknown": 0.024, "Glycerin": 0.024}  # ms, skips the pulse itself
grid = np.arange(0, 151, 5.0)                                        # us after the peak
results = {}
fig, ax = plt.subplots(figsize=(7, 3.9))
for name in STYLE:
    times, curves = [], []
    for t, v in fids[name]:
        window = (t > SEARCH_FROM.get(name, 0.022)) & (t < 0.1)
        peak, height = t[window][v[window].argmax()], v[window].max()
        end = min(peak + 0.35, 0.195 if name == "Water" else np.inf)
        m = (t > peak + 0.01) & (t < end)
        p, _ = curve_fit(decay, t[m] - peak, v[m], p0=[height, 0.03, 15])
        times.append(p[1] * 1e3)
        u = (t - peak) * 1e3
        points = [height if g == 0 else np.mean(v[np.abs(u - g) <= 1]) for g in grid]
        curves.append((np.array(points) - p[2]) / (height - p[2]))
    value, error = mean_sd(times)
    results[name] = {"T2star_s": value / 1e6, "error_s": error / 1e6, "repeats_s": [q / 1e6 for q in times]}
    print(f"{name:9s} T2* = {value:.2f} +- {error:.2f} us")

    y, late = np.mean(curves, 0), grid >= 10
    q, _ = curve_fit(lambda t, a, T: a * np.exp(-t / T), grid[late], y[late], p0=[1, 20])
    line = np.linspace(10, 150, 200)
    ax.plot(line / 1e6, q[0] * np.exp(-line / q[1]), color=STYLE[name][0], ls=STYLE[name][3], lw=1, zorder=2)
    ax.plot(grid / 1e6, y, zorder=3, **marker(name, 3.8))
    legend_entry(ax, name, value / 1e6, error / 1e6, digits=1, exponent=-5)
ax.ticklabel_format(axis="x", style="sci", scilimits=(-5, -5), useMathText=True)
ax.set_xlim(-2e-6, 1.52e-4)
ax.axhline(0, color="#bdbdbd", lw=0.6)
ax.set_xlabel("Time after the FID peak (s)")
ax.set_ylabel("FID voltage / peak voltage")
ax.set_title(r"$T_2^*$ decay for all materials")
finish(fig, ax, r"$T_2^*$", "T2star_all_materials.pdf")
save("t2star.json", results)
