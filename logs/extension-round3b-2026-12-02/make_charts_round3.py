#!/usr/bin/env python3
"""Paper-style charts for HELIX extension round-3 (2026-12-02).

Reads ONLY the saved CSVs in charts_data/ (written by analyze_round3.py from
raw result.json trees) and renders each chart as 300-dpi PNG + PDF into
charts/. Style matches the 2026-12-02 completion run (serif, muted palette).

Figures:
  fig1  Pass@1 on pi-mono across 5 repeats (base vs clean, Wilson 95% CI)
  fig2  Text-only rate on pi-mono across 5 repeats
  fig3  Path B collection on 20 lcb train tasks: Pass@1 + text-only by
        harness x arm (train-task trace collection, NOT an eval)
  fig4  Heatmap: per-task PASS/FAIL on pi-mono (30 tasks x 5 repeats x 2 arms)
  fig5  Heatmap: per-task collection outcomes (20 lcb x harness x arm)
  fig6  Clean adapter historical training loss vs step (+ LR twin axis);
        helix-lora-xfer was NOT trained (yield gate failed) -> no xfer curve
  fig7  Per-task paired win/loss for R4 and R5 (Path A)
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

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


RUNS = ["O2_2026-11-20", "O1_2026-11-20", "R3_2026-11-25", "R4_2026-12-02", "R5_2026-12-02"]
RUN_LABELS = ["O2\n20/11", "O1\n20/11", "R3\n25/11", "R4\n02/12", "R5\n02/12"]

rep = read_csv("pimono_5repeats.csv")
rep_idx = {(r["run"], r["arm"]): r for r in rep}

# ---------- fig1: Pass@1 across 5 repeats ----------
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(len(RUNS))
w = 0.36
for i, arm in enumerate(("base", "clean")):
    rates = [100 * float(rep_idx[(r, arm)]["rate"]) for r in RUNS]
    lo = [100 * float(rep_idx[(r, arm)]["ci_lo"]) for r in RUNS]
    hi = [100 * float(rep_idx[(r, arm)]["ci_hi"]) for r in RUNS]
    pos = x + (i - 0.5) * w
    ax.bar(pos, rates, w, color=BASE_C if arm == "base" else CLEAN_C,
           edgecolor="white", label=arm)
    ax.errorbar(pos, rates,
                yerr=[[r - l for r, l in zip(rates, lo)], [h - r for r, h in zip(rates, hi)]],
                fmt="none", ecolor="black", elinewidth=0.9, capsize=3)
    for p, r, h in zip(pos, RUNS, hi):
        row = rep_idx[(r, arm)]
        ax.text(p, h + 2.0, f"{row['pass']}/{row['scored']}", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x)
ax.set_xticklabels(RUN_LABELS)
ax.set_ylabel("Pass@1 (%)")
ax.set_ylim(0, 108)
ax.set_title("Pass@1 on pi-mono, held3+held4 (30 tasks), 5 repeats")
ax.legend(frameon=False)
save(fig, "fig1_pimono_5repeats_pass1")

# ---------- fig2: text-only rate across 5 repeats ----------
fig, ax = plt.subplots(figsize=(6.4, 3.4))
for i, arm in enumerate(("base", "clean")):
    rates = [100 * float(rep_idx[(r, arm)]["text_only_rate"]) for r in RUNS]
    pos = x + (i - 0.5) * w
    ax.bar(pos, rates, w, color=BASE_C if arm == "base" else CLEAN_C,
           edgecolor="white", label=arm)
    for p, r in zip(pos, RUNS):
        row = rep_idx[(r, arm)]
        ax.text(p, 100 * float(row["text_only_rate"]) + 0.4,
                f"{row['text_only']}/{row['scored']}", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x)
ax.set_xticklabels(RUN_LABELS)
ax.set_ylabel("Text-only rate (%)")
ax.set_ylim(0, 20)
ax.set_title("Text-only rate (0 tool calls) on pi-mono, 5 repeats")
ax.legend(frameon=False)
save(fig, "fig2_pimono_5repeats_textonly")

# ---------- fig3: Path B collection by harness x arm ----------
coll = read_csv("collect_summary.csv")
coll_idx = {(r["harness"], r["arm"]): r for r in coll}
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.6), sharey=True)
harnesses = ["opencode", "hermes-agent"]
xh = np.arange(len(harnesses))
for ax, metric, title in ((axes[0], "rate", "Pass@1 (%)"),
                          (axes[1], "text_only_rate", "Text-only rate (%)")):
    for i, arm in enumerate(("base", "clean")):
        vals = [100 * float(coll_idx[(h, arm)][metric]) for h in harnesses]
        pos = xh + (i - 0.5) * w
        ax.bar(pos, vals, w, color=BASE_C if arm == "base" else CLEAN_C,
               edgecolor="white", label=arm)
        for p, h in zip(pos, harnesses):
            row = coll_idx[(h, arm)]
            k = row["pass"] if metric == "rate" else row["text_only"]
            ax.text(p, 100 * float(row[metric]) + 2.0, f"{k}/{row['scored']}",
                    ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(xh)
    ax.set_xticklabels(harnesses)
    ax.set_title(title)
    ax.set_ylim(0, 112)
axes[0].set_ylabel("%")
axes[0].legend(frameon=False)
fig.suptitle("Path B trace collection on 20 lcb TRAIN tasks (not an eval)", fontsize=10)
save(fig, "fig3_collect_by_harness")

# ---------- fig4: heatmap per-task pi-mono ----------
per_task = read_csv("pimono_per_task.csv")
tasks = sorted({r["task_id"] for r in per_task})
# matrix: rows=tasks, cols=10 (run x arm); 1=PASS, 0=FAIL, -1=INFRA-excluded
cols = [(run, arm) for run in RUNS for arm in ("base", "clean")]
mat = np.full((len(tasks), len(cols)), np.nan)
tidx = {t: i for i, t in enumerate(tasks)}
for r in per_task:
    for arm in ("base", "clean"):
        j = cols.index((r["run"], arm))
        v = r[arm]
        mat[tidx[r["task_id"]], j] = 1.0 if v == "PASS" else (0.0 if v == "FAIL" else -1.0)
cmap = ListedColormap(["#D9D9D9", "#E8DCC8", "#5B7CA6"])
fig, ax = plt.subplots(figsize=(6.8, 7.2))
ax.imshow(mat, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(len(cols)))
ax.set_xticklabels([f"{run.split('_')[0]}\n{arm}" for run, arm in cols], fontsize=7)
ax.set_yticks(range(len(tasks)))
ax.set_yticklabels([t.replace("held3_", "h3_").replace("held4_", "h4_") for t in tasks], fontsize=6.5)
ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(tasks), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.6)
ax.tick_params(which="minor", length=0)
ax.set_title("Per-task outcome on pi-mono (held3+held4): PASS / FAIL / INFRA-excluded")
ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS"),
                   Patch(facecolor="#E8DCC8", label="FAIL"),
                   Patch(facecolor="#D9D9D9", label="INFRA-excluded")],
          loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=False)
save(fig, "fig4_heatmap_pimono_per_task")

# ---------- fig5: heatmap collection outcomes ----------
coll_pt = read_csv("collect_per_task.csv")
lcb_tasks = sorted({r["task_id"] for r in coll_pt})
ccols = [(h, a) for h in ("opencode", "hermes-agent") for a in ("base", "clean")]
# value: 2=PASS+tools, 1=FAIL+tools, 0=text-only FAIL, -1=INFRA
cmat = np.full((len(lcb_tasks), len(ccols)), np.nan)
ctidx = {t: i for i, t in enumerate(lcb_tasks)}
for r in coll_pt:
    j = ccols.index((r["harness"], r["arm"]))
    if r["classification"] == "INFRA":
        v = -1.0
    elif r["classification"] == "PASS":
        v = 2.0
    elif int(r["n_tool_calls"]) > 0:
        v = 1.0
    else:
        v = 0.0
    cmat[ctidx[r["task_id"]], j] = v
cmap2 = ListedColormap(["#D9D9D9", "#F0E6D2", "#C9B18C", "#5B7CA6"])
fig, ax = plt.subplots(figsize=(5.6, 6.4))
ax.imshow(cmat, cmap=cmap2, vmin=-1, vmax=2, aspect="auto")
ax.set_xticks(range(len(ccols)))
ax.set_xticklabels([f"{h}\n{a}" for h, a in ccols], fontsize=7.5)
ax.set_yticks(range(len(lcb_tasks)))
ax.set_yticklabels(lcb_tasks, fontsize=6.5)
ax.set_xticks(np.arange(-0.5, len(ccols), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(lcb_tasks), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.6)
ax.tick_params(which="minor", length=0)
ax.set_title("Path B collection outcomes per lcb train task")
ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS + tools (SFT yield)"),
                   Patch(facecolor="#C9B18C", label="FAIL + tools"),
                   Patch(facecolor="#F0E6D2", label="text-only FAIL"),
                   Patch(facecolor="#D9D9D9", label="INFRA")],
          loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=2, frameon=False)
save(fig, "fig5_heatmap_collect_per_task")

# ---------- fig6: clean historical training loss ----------
train = read_csv("training_loss_clean.csv")
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.4), sharey=True)
for ax, stage in zip(axes, ("sft", "dpo")):
    rows = [r for r in train if r["stage"] == stage]
    steps = [int(r["step"]) for r in rows]
    loss = [float(r["loss"]) for r in rows]
    lr = [float(r["learning_rate"]) for r in rows]
    ax.plot(steps, loss, color=CLEAN_C, marker="o", markersize=4, linewidth=1.4,
            label="training loss")
    ax.set_xlabel("step")
    ax.set_title(f"{stage.upper()} stage")
    ax2 = ax.twinx()
    ax2.plot(steps, lr, color=GREY, linestyle="--", linewidth=1.1, label="learning rate")
    ax2.set_ylabel("learning rate", fontsize=8)
    ax2.tick_params(labelsize=7)
    ax2.spines["top"].set_visible(False)
axes[0].set_ylabel("loss")
fig.suptitle("helix-lora-clean historical training loss (2026-11-20); "
             "helix-lora-xfer NOT trained (yield gate failed)", fontsize=9)
save(fig, "fig6_training_loss_clean")

# ---------- fig7: paired win/loss R4 + R5 ----------
fig, axes = plt.subplots(1, 2, figsize=(6.8, 7.0), sharey=True)
outcome_color = {"clean_win": CLEAN_C, "base_win": BASE_C,
                 "both_pass": "#B9C4D4", "both_fail": "#E8DCC8",
                 "infra_excluded": "#D9D9D9"}
for ax, run in zip(axes, ("R4_2026-12-02", "R5_2026-12-02")):
    rows = [r for r in per_task if r["run"] == run]
    rows.sort(key=lambda r: r["task_id"])
    y = np.arange(len(rows))
    for yy, r in zip(y, rows):
        ax.scatter([0], [yy], s=90, marker="s",
                   color=outcome_color[r["outcome"]], edgecolor="black", linewidth=0.5)
        ax.text(0.18, yy, f"base {r['base_tools']}t / clean {r['clean_tools']}t",
                va="center", fontsize=6.5)
    ax.set_xlim(-0.4, 1.6)
    ax.set_xticks([])
    ax.set_yticks(y)
    ax.set_yticklabels([r["task_id"].replace("held3_", "h3_").replace("held4_", "h4_")
                        for r in rows], fontsize=6.5)
    ax.invert_yaxis()
    ax.set_title(run.split("_")[0] + " paired outcomes")
axes[0].legend(handles=[Patch(facecolor=CLEAN_C, edgecolor="black", label="clean win"),
                        Patch(facecolor=BASE_C, edgecolor="black", label="base win"),
                        Patch(facecolor="#B9C4D4", edgecolor="black", label="both PASS"),
                        Patch(facecolor="#E8DCC8", edgecolor="black", label="both FAIL")],
               loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=2, frameon=False)
fig.suptitle("Per-task paired outcomes, R4/R5 (tool counts shown)", fontsize=10)
save(fig, "fig7_paired_R4R5_winloss")

print("done")
