"""The two T1 figures of the paper, from results.json (run t1_analysis.py first).

Writes figures/*.tex and, if pdflatex (with pgfplots) is installed, figures/*.pdf.

Run: python make_figures.py
"""
import json
import math
import shutil
import subprocess
from pathlib import Path

from t1_analysis import SOLUTIONS

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"

# sample: (colour, marker, name), in the order of the legend
STYLE = {
    "water": ("sW", "diamond*", "Water"),
    "0.125": ("sB", "*", r"0.125\%"),
    "0.25": ("sO", "triangle*", r"0.25\%"),
    "unknown": ("black", "star", "Unknown"),
    "0.5": ("sT", "triangle*,mark options={rotate=180}", r"0.5\%"),
    "glyc": ("sG", "square*", "Glycerin"),
    "1": ("sY", "square", r"1\%"),
    "2": ("sP", "+", r"2\%"),
    "4": ("sN", "x", r"4\%"),
    "8": ("sV", "o", r"8\%"),
}

HEADER = r"""\documentclass[border=3pt,varwidth=20cm]{standalone}
\usepackage{amsmath,xcolor,pgfplots}
\pgfplotsset{compat=1.17,paper/.style={grid=major,grid style={black!10},tick align=inside,title style={font=\normalsize}}}
\definecolor{sB}{RGB}{30,120,210}
\definecolor{sO}{RGB}{225,85,25}
\definecolor{sT}{RGB}{15,150,125}
\definecolor{sY}{RGB}{205,145,15}
\definecolor{sP}{RGB}{225,75,140}
\definecolor{sN}{RGB}{20,140,30}
\definecolor{sV}{RGB}{105,80,215}
\definecolor{sG}{RGB}{110,110,110}
\definecolor{sW}{RGB}{122,82,48}
\begin{document}
\setlength{\textwidth}{17.8cm}
"""
FOOTER = "\n\\end{document}\n"


def scientific(value, error):
    """(a +- b) x 10^n, with two digits in the error if its first digit is 1."""
    power = math.floor(math.log10(value))
    value, error = value / 10**power, error / 10**power
    first = math.floor(math.log10(error))
    digits = -first + (1 if error / 10**first < 1.95 else 0)
    if power == 0:
        return rf"{value:.{digits}f}\pm{error:.{digits}f}"
    return rf"({value:.{digits}f}\pm{error:.{digits}f})\times10^{{{power}}}"


def recovery_figure(samples):
    lines = [r"""\begin{tikzpicture}
\begin{semilogxaxis}[paper,width=0.66\textwidth,height=7.2cm,title={$T_1$ recovery for all materials},xmin=0.00007,xmax=15,ymin=-0.05,ymax=1.5,xlabel={Delay $t_d$ (s)},ylabel={Signal height / $A$},legend style={at={(1.02,0.5)},anchor=west,draw=none,font=\footnotesize},legend cell align=left]
\addlegendimage{empty legend}\addlegendentry{\hspace{1.5cm}$T_1$}"""]
    for sample, (colour, marker, name) in STYLE.items():
        r = samples[sample]
        points = "".join(f"({d / 1e3:g},{(h - r['C']) / r['A']:.3f})" for d, h in zip(r["delays"], r["heights"]))
        dashed = ",dashed" if sample == "glyc" else ""
        low, high = min(r["delays"]) * 0.8e-3, max(r["delays"]) * 1.1e-3
        lines += [
            rf"\addplot[{colour},thick{dashed},forget plot,domain={low:.3g}:{high:.3g},samples=70] "
            rf"{{abs(1-2*exp(-x/{r['T1'] / 1e3:.4g}))}};",
            rf"\addplot[only marks,{colour},mark={marker},mark size=2pt] coordinates {{{points}}};",
            rf"\addlegendentry{{{name}: ${scientific(r['T1'] / 1e3, r['error'] / 1e3)}$~s}}",
        ]
    lines.append("\\end{semilogxaxis}\n\\end{tikzpicture}")
    return "\n".join(lines)


def rate_panel(samples, line, title, limits, show_unknown):
    points = "".join(
        f"({s},{1e3 / samples[s]['T1']:.4g}) +- (0,{1e3 * samples[s]['error'] / samples[s]['T1'] ** 2:.3g})"
        for s in SOLUTIONS)
    text = rf"""\begin{{tikzpicture}}
\begin{{axis}}[paper,width=0.47\textwidth,height=6cm,xlabel={{CuSO$_4$ concentration (\%)}},ylabel={{$1/T_1$ (s$^{{-1}}$)}},legend pos=north west,legend style={{draw=none,font=\footnotesize}},legend cell align=left,title={{{title}}},{limits}]
\addplot[sO,thick,dashed,domain=0:8.5,samples=2] {{{line['intercept']:.2f}+{line['slope']:.2f}*x}};
\addlegendentry{{Linear fit}}
\addplot[only marks,sB,mark=*,mark size=2pt,error bars/.cd,y dir=both,y explicit] coordinates {{{points}}};
\addlegendentry{{CuSO$_4$ solutions}}
\addplot[only marks,sW,mark=diamond*,mark size=2.5pt] coordinates {{(0,{1e3 / samples['water']['T1']:.3g})}};
\addlegendentry{{Water}}
"""
    if show_unknown:
        text += (rf"\addplot[only marks,black,mark=star,mark size=3.5pt,thick] coordinates "
                 rf"{{({line['unknown']:.3f},{1e3 / samples['unknown']['T1']:.4g})}};"
                 "\n\\addlegendentry{Unknown}\n")
    return text + "\\end{axis}\n\\end{tikzpicture}"


def rate_figure(samples, line):
    left = rate_panel(samples, line, "All concentrations", "xmin=0,xmax=8.5,ymin=-10,ymax=800", False)
    right = rate_panel(samples, line, r"Zoom on 0 to 1\%", "xmin=0,xmax=1.08,ymin=-5,ymax=100", True)
    return left + "\\hspace{4mm}\n" + right


def main():
    with open(HERE / "results.json") as file:
        results = json.load(file)
    samples, line = results["samples"], results["line"]
    OUT.mkdir(exist_ok=True)
    figures = {"T1_all_materials": recovery_figure(samples),
               "rate_T1_vs_concentration": rate_figure(samples, line)}
    for name, body in figures.items():
        (OUT / f"{name}.tex").write_text(HEADER + body + FOOTER)
        if shutil.which("pdflatex"):
            subprocess.run(["pdflatex", "-interaction=batchmode", f"{name}.tex"], cwd=OUT, check=True,
                           stdout=subprocess.DEVNULL)
            print(f"figures/{name}.pdf")
        else:
            print(f"figures/{name}.tex (pdflatex not found, no PDF made)")


if __name__ == "__main__":
    main()
