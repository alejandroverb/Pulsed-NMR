"""Shared helpers: file paths, reading the oscilloscope recordings, fit models and plot style."""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
DATA, RESULTS, FIGURES = ROOT / "data", ROOT / "results", ROOT / "figures"
RESULTS.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

CONCENTRATIONS = ["0.125", "0.25", "0.5", "1", "2", "4", "8"]  # CuSO4, in %

plt.rcParams.update({
    "pdf.fonttype": 42, "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "axes.linewidth": 0.7,
})

# colour, marker, filled marker?, line style (the markers stay distinct in greyscale)
STYLE = {
    "Water": ("#7a5230", "D", True, "-"), "0.125%": ("#257de0", "o", True, "-"),
    "0.25%": ("#d9541e", "^", True, "-"), "Unknown": ("#191919", "*", True, "-"),
    "0.5%": ("#00957a", "v", True, "-"), "1%": ("#c98500", "s", False, "-"),
    "2%": ("#d64f92", "P", True, "-"), "4%": ("#008a17", "X", True, "-"),
    "Glycerin": ("#6f6f6f", "s", True, "--"), "8%": ("#6a4ce2", "o", False, "-"),
}


def read_sheets(path, columns=2):
    """Return {sheet name: array} with the numeric rows of every recording in a workbook."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for sheet in book.worksheets:
        rows = [r[:columns] for r in sheet.iter_rows(values_only=True)
                if r and len(r) >= columns
                and all(isinstance(x, (int, float)) for x in r[:columns])]
        if len(rows) > 100:
            out[sheet.title] = np.array(rows, float)
    return out


def decay(t, amplitude, time_constant, background):
    """Exponential decay with a constant background (used for T2 and T2*)."""
    return amplitude * np.exp(-t / time_constant) + background


def mean_sd(values):
    """Mean and standard deviation (N - 1) of repeated measurements."""
    return float(np.mean(values)), float(np.std(values, ddof=1))


def load_t1():
    """T1 recordings: {sample: [(delay in ms, time in ms, voltage in mV), ...]}, only t >= 0."""
    files = {f"{c}%": DATA / "T1" / f"{c}_ T1.xlsx" for c in CONCENTRATIONS}
    files.update({"Unknown": DATA / "Unknown T1.xlsx", "Glycerin": DATA / "glyc T1.xlsx"})
    out = {}
    for name, path in files.items():
        runs = []
        for title, d in read_sheets(path).items():
            delay = re.search(r"DT\s*([\d.]+)\s*ms", title)
            if delay:
                d = d[d[:, 0] >= 0]
                runs.append((float(delay.group(1)), d[:, 0] * 1e3, d[:, 1] * 1e3))
        out[name] = sorted(runs, key=lambda r: r[0])
    return out


def load_t2():
    """Echo trains and FIDs: (trains, fids), each {sample: [(time in ms, voltage in mV), ...]}."""
    files = {p.name.split("_")[0] + "%": p for p in (DATA / "T2").glob("*.xlsx")}
    files.update({"Unknown": DATA / "Unknown T2.xlsx", "Glycerin": DATA / "glyc T2.xlsx",
                  "Water": DATA / "water T2.xlsx"})
    trains, fids = {}, {}
    for name, path in files.items():
        trains[name], fids[name] = [], []
        for title, d in read_sheets(path).items():
            (fids if "star" in title else trains)[name].append((d[:, 0] * 1e3, d[:, 1] * 1e3))
    return trains, fids


def marker(name, size=3.4):
    colour, symbol, filled, _ = STYLE[name]
    scale = {"*": 1.7, "P": 1.25, "X": 1.25, "^": 1.25, "v": 1.25}.get(symbol, 1)
    return dict(marker=symbol, ls="", color=colour, mfc=colour if filled else "white",
                mec="white" if filled and symbol != "*" else colour,
                mew=0.3 if filled else 0.8, ms=size * scale)


def legend_entry(ax, name, value, error, digits=2, exponent=None):
    """Add 'name: (value +- error) x 10^n s' to the legend; value and error are in seconds."""
    n = int(np.floor(np.log10(value))) if exponent is None else exponent
    label = (rf"{name}: $({value / 10**n:.{digits}f}\pm{error / 10**n:.{digits}f})"
             rf"\times10^{{{n}}}$ s")
    ax.plot([], [], lw=1, label=label, **{**marker(name, 4.4), "ls": STYLE[name][3]})


def finish(fig, ax, title, filename):
    ax.grid(True, color="#e4e4e4", lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(direction="in")
    ax.legend(title=title, frameon=False, loc="center left", bbox_to_anchor=(1, 0.5),
              handlelength=2.2)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIGURES / filename)
    plt.close(fig)


def save(name, data):
    (RESULTS / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def load(name):
    return json.loads((RESULTS / name).read_text())
