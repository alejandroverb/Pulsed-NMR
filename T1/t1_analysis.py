"""T1 from inversion recovery, 1/T1 against CuSO4 concentration, and the unknown sample.

Each sheet of data/T1_<sample>.xlsx is one oscilloscope trace; the sheet name
gives the delay between the 180 and 90 degree pulses ("DT <delay>ms").

Run: python t1_analysis.py      (writes results.json)
"""
import json
import re
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
SOLUTIONS = ["0.125", "0.25", "0.5", "1", "2", "4", "8"]  # % CuSO4
SAMPLES = SOLUTIONS + ["glyc", "unknown"]
CONCENTRATION = np.array([float(s) for s in SOLUTIONS])

# Time windows (us after the trigger) for the height of the signal.
WINDOW = (35, 55)
LATER_WINDOWS = [(35, 65), (40, 70), (45, 80)]  # used for the systematic error

# Recordings that are not used (delay in ms).
# 4%: the time between the pulses is not the written delay (0.5, 3.6),
#     or the first pulse is not seen (0.1, 0.2).
# 0.5%: the 5 ms point does not agree with the other points.
BAD_RECORDINGS = {"4": [0.1, 0.2, 0.5, 3.6]}
REJECTED = {**BAD_RECORDINGS, "0.5": [5.0]}


def load_traces():
    """Return {sample: {delay in ms: array of (time in s, voltage in V)}}."""
    traces = {}
    for sample in SAMPLES:
        book = load_workbook(HERE / "data" / f"T1_{sample}.xlsx", read_only=True, data_only=True)
        traces[sample] = {}
        for sheet in book.worksheets:
            match = re.search(r"DT\s*([\d.]+)", sheet.title)
            if match:
                rows = [r[:2] for r in sheet.iter_rows(min_row=2, values_only=True)
                        if r and isinstance(r[0], (int, float))]
                traces[sample][float(match[1])] = np.array(rows, dtype=float)
        book.close()
    return traces


def signal_heights(traces, window=WINDOW, rejected=()):
    """Delays (ms) and heights (mV): mean in the window minus the median before the pulse."""
    delays = np.array(sorted(d for d in traces if d not in rejected))
    heights = []
    for delay in delays:
        time, voltage = traces[delay][:, 0] * 1e6, traces[delay][:, 1] * 1e3
        baseline = np.median(voltage[(time > -300) & (time < -50)])
        heights.append(voltage[(time > window[0]) & (time < window[1])].mean() - baseline)
    return delays, np.array(heights)


def recovery(delay, amplitude, t1, background, b=1.0):
    """S = A |1 - 2b exp(-t/T1)| + C. b = 1 is a full reversal by the 180 degree pulse."""
    return amplitude * np.abs(1 - 2 * b * np.exp(-delay / t1)) + background


def fit_recovery(delays, heights, b=1.0):
    """Least-squares fit of one sample. Returns (A, T1, C), the error of T1 and the rms."""
    null = delays[np.argmin(heights)]
    fits = [least_squares(lambda p: recovery(delays, *p, b) - heights,
                          [np.ptp(heights), null * factor, heights.min()], x_scale=[50, null, 10])
            for factor in (0.8, 1.2, 1.5, 2.2)]  # several starting points
    best = min(fits, key=lambda f: f.cost)
    rms = np.sqrt(2 * best.cost / (len(delays) - 3))
    covariance = np.linalg.inv(best.jac.T @ best.jac) * rms**2
    return best.x, np.sqrt(covariance[1, 1]), rms


def jackknife_error(delays, heights):
    """Error of T1 from repeating the fit without one point each time."""
    n = len(delays)
    t1 = np.array([fit_recovery(np.delete(delays, i), np.delete(heights, i))[0][1] for i in range(n)])
    return np.sqrt((n - 1) / n * np.sum((t1 - t1.mean()) ** 2))


def analyse(traces, rejected=REJECTED):
    """T1 of every sample, with the statistical and systematic errors (ms)."""
    results = {}
    for sample in SAMPLES:
        skip = rejected.get(sample, [])
        delays, heights = signal_heights(traces[sample], rejected=skip)
        params, fit_error, rms = fit_recovery(delays, heights)
        statistical = max(fit_error, jackknife_error(delays, heights))
        later = [fit_recovery(*signal_heights(traces[sample], w, skip))[0][1] for w in LATER_WINDOWS]
        systematic = max(abs(t - params[1]) for t in later)
        results[sample] = {
            "delays": delays.tolist(), "heights": heights.tolist(),
            "A": params[0], "T1": params[1], "C": params[2], "rms": rms,
            "statistical": statistical, "systematic": systematic,
            "error": np.hypot(statistical, systematic),
        }
    return results


def fit_line(t1, error):
    """Weighted line 1/T1 = intercept + slope * c, and the unknown concentration.

    t1 and error are dictionaries in ms. The errors of the fit are multiplied by
    sqrt(reduced chi-squared) when it is larger than 1.
    """
    rate = np.array([1e3 / t1[s] for s in SOLUTIONS])
    rate_error = np.array([1e3 * error[s] / t1[s] ** 2 for s in SOLUTIONS])
    design = np.c_[np.ones(len(rate)), CONCENTRATION]
    covariance = np.linalg.inv(design.T @ (design / rate_error[:, None] ** 2))
    intercept, slope = covariance @ (design.T @ (rate / rate_error**2))
    residuals = (rate - intercept - slope * CONCENTRATION) / rate_error
    chi2_red = np.sum(residuals**2) / (len(rate) - 2)
    covariance *= max(chi2_red, 1)

    unknown = 1e3 / t1["unknown"]
    unknown_error = 1e3 * error["unknown"] / t1["unknown"] ** 2
    c = (unknown - intercept) / slope
    gradient = np.array([-1, -c]) / slope
    c_error = np.sqrt(gradient @ covariance @ gradient + (unknown_error / slope) ** 2)
    return {"intercept": intercept, "slope": slope,
            "intercept_error": np.sqrt(covariance[0, 0]), "slope_error": np.sqrt(covariance[1, 1]),
            "chi2_red": chi2_red, "unknown": c, "unknown_error": c_error}


def interpolate_unknown(t1):
    """Unknown concentration from its two neighbours only (straight line in log-log)."""
    rates = np.log([1e3 / t1[s] for s in SOLUTIONS])
    return float(np.exp(np.interp(np.log(1e3 / t1["unknown"]), rates, np.log(CONCENTRATION))))


def main():
    traces = load_traces()
    results = analyse(traces)
    t1 = {s: r["T1"] for s, r in results.items()}
    error = {s: r["error"] for s, r in results.items()}
    line = fit_line(t1, error)

    print("sample    n    T1 (ms)            1/T1 (1/s)         longest delay / T1")
    for s, r in results.items():
        rate, rate_error = 1e3 / r["T1"], 1e3 * r["error"] / r["T1"] ** 2
        print(f"{s:8s} {len(r['delays']):2d}   {r['T1']:7.2f} +- {r['error']:5.2f}   "
              f"{rate:7.2f} +- {rate_error:6.2f}   {max(r['delays']) / r['T1']:.1f}")
    print(f"\n1/T1 = ({line['intercept']:.1f} +- {line['intercept_error']:.1f}) + "
          f"({line['slope']:.1f} +- {line['slope_error']:.1f}) c,  "
          f"reduced chi-squared = {line['chi2_red']:.2f}")
    print(f"unknown sample: {line['unknown']:.3f} +- {line['unknown_error']:.3f} %")
    print(f"unknown sample from 0.25% and 0.5% only: {interpolate_unknown(t1):.2f} %")

    with open(HERE / "results.json", "w") as file:
        json.dump({"samples": results, "line": line}, file, indent=1)


if __name__ == "__main__":
    main()
