"""Checks of the T1 analysis that are quoted in the paper.

1. Is the magnetization fully reversed? All the samples are fitted together, with
   a common factor b (b = 1: full reversal; just after the pulse M = (1 - 2b) M0).
2. Is the detector linear? Fit with b = 1 and a signal that goes as |M|^p.
3. The result with the rejected 0.5% point at 5 ms.
4. The line without one of the solutions each time.

Run: python checks.py
"""
import numpy as np
from scipy.optimize import least_squares

from t1_analysis import (BAD_RECORDINGS, CONCENTRATION, REJECTED, SAMPLES, SOLUTIONS, analyse,
                         fit_line, load_traces, signal_heights)


def joint_fit(data, weights, start, free_b=False, free_power=False):
    """Fit all the samples together. Returns chi2, b, error of b, power and {sample: T1}."""
    def unpack(v):
        extra = list(v[3 * len(SAMPLES):])
        b = extra.pop(0) if free_b else 1.0
        power = extra.pop(0) if free_power else 1.0
        return b, power

    def residuals(v):
        b, power = unpack(v)
        out = []
        for i, s in enumerate(SAMPLES):
            amplitude, t1, background = v[3 * i:3 * i + 3]
            delays, heights = data[s]
            m = np.abs(1 - 2 * b * np.exp(-delays / t1))
            out.append((amplitude * (m + 1e-9) ** power + background - heights) / weights[s])
        return np.concatenate(out)

    v0 = np.concatenate([start[s] for s in SAMPLES] + [[0.85] * free_b, [1.3] * free_power])
    fit = least_squares(residuals, v0, x_scale=np.maximum(np.abs(v0), 0.05))
    b, power = unpack(fit.x)
    b_error = 0.0
    if free_b:
        b_error = np.sqrt(np.linalg.inv(fit.jac.T @ fit.jac)[3 * len(SAMPLES), 3 * len(SAMPLES)])
    params = {s: fit.x[3 * i:3 * i + 3] for i, s in enumerate(SAMPLES)}
    return 2 * fit.cost, b, b_error, power, params


def main():
    traces = load_traces()
    results = analyse(traces)
    data = {s: signal_heights(traces[s], rejected=REJECTED.get(s, [])) for s in SAMPLES}
    full = {s: np.array([results[s]["A"], results[s]["T1"], results[s]["C"]]) for s in SAMPLES}
    error = {s: results[s]["error"] for s in SAMPLES}

    # Free b. The weight of each sample is its rms scatter, found by repeating the fit.
    params = {s: full[s] * [1, 1.25, 1] for s in SAMPLES}
    weights = {s: 2.0 for s in SAMPLES}
    for _ in range(15):
        chi2_b, b, b_error, _, params = joint_fit(data, weights, params, free_b=True)
        last_weights = weights
        weights = {}
        for s in SAMPLES:
            delays, heights = data[s]
            amplitude, t1, background = params[s]
            rest = amplitude * np.abs(1 - 2 * b * np.exp(-delays / t1)) + background - heights
            weights[s] = np.sqrt(np.sum(rest**2) / (len(delays) - 3 - 1 / len(SAMPLES)))
    weights = last_weights
    chi2_full = joint_fit(data, weights, full)[0]
    chi2_power, _, _, power, params_power = joint_fit(data, weights, full, free_power=True)

    def report(name, chi2, p):
        ratio = [p[s][1] / full[s][1] for s in SAMPLES]
        line = fit_line({s: p[s][1] for s in SAMPLES}, error)
        print(f"{name}: chi2 = {chi2:.0f}, T1 / T1(paper) = {min(ratio):.2f} to {max(ratio):.2f}, "
              f"slope = {line['slope']:.0f}, intercept = {line['intercept']:.1f}, "
              f"unknown = {line['unknown']:.2f} %")

    print("Response of the sample and of the detector")
    report("  full reversal, linear detector   ", chi2_full, full)
    report("  partial reversal, linear detector", chi2_b, params)
    print(f"      b = {b:.3f} +- {b_error:.3f}, M = -({2 * b - 1:.2f} +- {2 * b_error:.2f}) M0 after the "
          f"pulse, chi2 is {chi2_full / chi2_b:.1f} times smaller")
    report("  full reversal, signal ~ |M|^p    ", chi2_power, params_power)
    print(f"      p = {power:.2f}")

    print("\nWith the 0.5% point at 5 ms")
    with_point = analyse(traces, BAD_RECORDINGS)
    r = with_point["0.5"]
    line = fit_line({s: with_point[s]["T1"] for s in SAMPLES}, {s: with_point[s]["error"] for s in SAMPLES})
    print(f"  T1(0.5%) = {r['T1']:.1f} +- {r['error']:.1f} ms, scatter {r['rms'] / results['0.5']['rms']:.1f} "
          f"times larger, unknown = {line['unknown']:.3f} %")

    print("\nLine without one solution")
    rate = np.array([1e3 / full[s][1] for s in SOLUTIONS])
    rate_error = np.array([1e3 * error[s] / full[s][1] ** 2 for s in SOLUTIONS])
    for i, s in enumerate(SOLUTIONS):
        keep = np.arange(len(SOLUTIONS)) != i
        slope, intercept = np.polyfit(CONCENTRATION[keep], rate[keep], 1, w=1 / rate_error[keep])
        print(f"  without {s:5s}%: slope = {slope:.1f}, intercept = {intercept:.1f}")


if __name__ == "__main__":
    main()
