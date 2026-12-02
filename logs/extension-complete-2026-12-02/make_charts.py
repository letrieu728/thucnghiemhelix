#!/usr/bin/env python3
"""Publication-style charts for HELIX extension completion (2026-12-02).

Reads the CSV data files in charts_data/ (written by analyze.py from raw
result.json trees) and renders each chart as 300-dpi PNG + PDF into charts/.
Style: serif, muted palette, labeled axes, Wilson 95% CI error bars.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

EV = Path(__file__).resolve().parent
DATA = EV / "charts_data"
OUT = EV / "charts"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Noto Serif", "Times New Roman"],
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.dpi": 150,
})

BASE_C = "#5B7CA6"   # muted slate blue
CLEAN_C = "#C08A3E"  # muted ochre
GREY = "#8A8A8A"


def read_csv(name):
    with open(DATA / name) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=300)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print(f"wrote charts/{name}.png + .pdf")


# ---------- Chart 1: Pass@1 by harness ----------
def chart_pass1():
    rows = read_csv("pass1_by_harness.csv")
    groups = [("pi-mono", "pi-mono\n(3 runs pooled,\nhistorical)"),
              ("opencode", "opencode\n(new)"),
              ("hermes-agent", "hermes-agent\n(new)")]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    x = np.arange(len(groups))
    w = 0.36
    for i, (harness, label) in enumerate(groups):
        for j, arm in enumerate(("base", "clean")):
            r = next(r for r in rows if r["harness"] == harness and r["arm"] == arm)
            rate = float(r["rate"]) * 100
            lo = float(r["ci_lo"]) * 100
            hi = float(r["ci_hi"]) * 100
            pos = i + (j - 0.5) * w
            ax.bar(pos, rate, w, color=BASE_C if arm == "base" else CLEAN_C,
                   edgecolor="white", label=arm if i == 0 else None)
            ax.errorbar(pos, rate, yerr=[[rate - lo], [hi - rate]], fmt="none",
                        ecolor="black", elinewidth=0.9, capsize=3)
            ax.text(pos, hi + 2.5, f"{r['pass']}/{r['scored']}", ha="center",
                    va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([g[1] for g in groups])
    ax.set_ylabel("Pass@1 (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Pass@1: base vs helix-lora-clean by harness (held3+held4, 30 tasks)\n"
                 "error bars: Wilson 95% CI")
    ax.legend(frameon=False, loc="upper right")
    save(fig, "fig1_pass1_by_harness")


# ---------- Chart 2: text-only rate by harness/set ----------
def chart_textonly():
    rows = read_csv("pass1_by_harness.csv")
    v6 = {r["arm"]: r for r in read_csv("phase2_v6_summary.csv")}
    held2_rows = read_csv("phase2b_held2.csv")
    # held2 text-only counts from paired csv (tools==0 among scored; no INFRA)
    h2 = {"base": sum(1 for r in held2_rows if int(r["base_tools"]) == 0),
          "clean": sum(1 for r in held2_rows if int(r["clean_tools"]) == 0)}
    groups = []
    for harness, label in (("pi-mono", "pi-mono\nheld3+4 pooled"),
                           ("opencode", "opencode\nheld3+4 (new)"),
                           ("hermes-agent", "hermes-agent\nheld3+4 (new)")):
        b = next(r for r in rows if r["harness"] == harness and r["arm"] == "base")
        c = next(r for r in rows if r["harness"] == harness and r["arm"] == "clean")
        groups.append((label,
                       int(b["text_only"]), int(b["scored"]),
                       int(c["text_only"]), int(c["scored"])))
    groups.append(("pi-mono v6\n(16 fixtures)",
                   int(v6["base"]["text_only"]), int(v6["base"]["scored"]),
                   int(v6["clean"]["text_only"]), int(v6["clean"]["scored"])))
    groups.append(("pi-mono held2\n(15 tasks, descr.)",
                   h2["base"], 15, h2["clean"], 15))

    def wilson(k, n):
        import math
        z = 1.959963984540054
        p = k / n
        d = 1 + z * z / n
        cen = (p + z * z / (2 * n)) / d
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
        return p * 100, max(0.0, cen - half) * 100, min(1.0, cen + half) * 100

    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    x = np.arange(len(groups))
    w = 0.36
    for i, (label, bk, bn, ck, cn) in enumerate(groups):
        for j, (k, n, arm) in enumerate(((bk, bn, "base"), (ck, cn, "clean"))):
            rate, lo, hi = wilson(k, n)
            pos = i + (j - 0.5) * w
            ax.bar(pos, rate, w, color=BASE_C if arm == "base" else CLEAN_C,
                   edgecolor="white", label=arm if i == 0 else None)
            ax.errorbar(pos, rate, yerr=[[max(0.0, rate - lo)], [max(0.0, hi - rate)]],
                        fmt="none", ecolor="black", elinewidth=0.9, capsize=3)
            ax.text(pos, hi + 2.5, f"{k}/{n}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([g[0] for g in groups])
    ax.set_ylabel("Text-only rate (% of scored runs, 0 tool calls)")
    ax.set_ylim(0, 108)
    ax.set_title("Text-only rate: base vs helix-lora-clean\nerror bars: Wilson 95% CI")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig2_textonly_by_harness_set")


# ---------- Chart 3: Phase 2 v6 per-fixture participation ----------
def chart_v6():
    rows = read_csv("phase2_v6_per_fixture.csv")
    labels = [r["fixture_id"].replace("livecodebench-v6-", "") for r in rows]
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for i, r in enumerate(rows):
        for j, arm in enumerate(("base", "clean")):
            part = r[f"{arm}_participation"] == "True"
            passed = r[f"{arm}_class"] == "PASS"
            tools = int(r[f"{arm}_tools"])
            yy = i + (0.22 if arm == "base" else -0.22)
            if passed:
                ax.scatter([tools], [yy], s=90, marker="*",
                           color=BASE_C if arm == "base" else CLEAN_C,
                           edgecolor="black", zorder=5)
            elif part:
                ax.scatter([tools], [yy], s=55, marker="o",
                           color=BASE_C if arm == "base" else CLEAN_C,
                           edgecolor="black", zorder=5)
            else:
                ax.scatter([tools], [yy], s=55, marker="x", color=GREY, zorder=5)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("Tool calls in run")
    ax.set_ylabel("v6 fixture (group-regenerated, public-test graded)")
    ax.set_title("Phase 2 (v6, pi-mono): per-fixture participation\n"
                 "base (upper) vs clean (lower); circle = participated, x = text-only, star = pass (none)")
    from matplotlib.lines import Line2D
    ax.legend(handles=[
        Line2D([0], [0], marker="o", color="w", markerfacecolor=BASE_C,
               markeredgecolor="black", markersize=7, label="base participated"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=CLEAN_C,
               markeredgecolor="black", markersize=7, label="clean participated"),
        Line2D([0], [0], marker="x", color=GREY, markersize=7, label="text-only"),
    ], frameon=False, loc="lower right")
    save(fig, "fig3_phase2_v6_per_fixture")


# ---------- Chart 4: Phase 1 per-task paired win/loss ----------
def chart_paired():
    rows = read_csv("phase1_paired_per_task.csv")
    tasks = []
    for r in rows:
        if r["task_id"] not in tasks:
            tasks.append(r["task_id"])
    outcome_c = {"both_pass": "#7A9B76", "both_fail": "#D9D9D9",
                 "clean_win": CLEAN_C, "base_win": BASE_C,
                 "infra_excluded": "#FFFFFF"}
    fig, ax = plt.subplots(figsize=(6.8, 4.8))
    for i, t in enumerate(tasks):
        for j, h in enumerate(("opencode", "hermes-agent")):
            r = next(r for r in rows if r["harness"] == h and r["task_id"] == t)
            ax.barh(i, 1, left=j, height=0.8,
                    color=outcome_c[r["outcome"]], edgecolor="white")
            sym = {"both_pass": "both pass", "both_fail": "both fail",
                   "clean_win": "clean", "base_win": "base",
                   "infra_excluded": "INFRA"}[r["outcome"]]
            ax.text(j + 0.5, i, sym, ha="center", va="center", fontsize=6.5,
                    color="black")
    ax.set_yticks(np.arange(len(tasks)))
    ax.set_yticklabels(tasks, fontsize=7)
    ax.invert_yaxis()
    ax.set_xticks([0.5, 1.5])
    ax.set_xticklabels(["opencode", "hermes-agent"])
    ax.set_xlim(0, 2)
    ax.grid(False)
    ax.set_title("Phase 1 per-task paired outcome (clean vs base)\n30 held3+held4 tasks")
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(color="#7A9B76", label="both pass"),
        Patch(color="#D9D9D9", label="both fail"),
        Patch(color=CLEAN_C, label="clean only"),
        Patch(color=BASE_C, label="base only"),
    ], frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.14), ncol=4)
    save(fig, "fig4_phase1_paired_per_task")


if __name__ == "__main__":
    chart_pass1()
    chart_textonly()
    chart_v6()
    chart_paired()
