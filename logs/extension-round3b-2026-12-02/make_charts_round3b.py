#!/usr/bin/env python3
"""Paper-style charts for HELIX extension round-3b (2026-12-02).

Reads ONLY saved CSVs (charts_data/ written by analyze_round3b.py from raw
result.json trees, plus two reference CSVs from the round-3 evidence dir)
and renders each chart as 300-dpi PNG + PDF into charts/. Style matches
the round-3 run (serif, muted palette).

Figures:
  fig1  Eval Pass@1 by harness x arm (base/clean/xfer, Wilson 95% CI)
  fig2  Eval text-only rate by harness x arm (Wilson 95% CI)
  fig3  Trace collection on 20 lcb TRAIN tasks: round-1 (base/clean) +
        round-2 stage 2a (realtool) Pass@1 and text-only (NOT an eval)
  fig4  Heatmap: per-task eval outcomes (30 tasks x harness x arm)
  fig5  Heatmap: round-2 collection outcomes per lcb task (realtool)
  fig6  Training loss vs step: helix-lora-xfer SFT (+ clean historical
        overlay) and DPO, LR twin axis
  fig7  Per-task paired outcomes xfer vs base, per harness
  fig8  Per-task paired outcomes xfer vs clean, per harness
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

EV = Path(__file__).resolve().parent
DATA = EV / "charts_data"
R3DATA = Path.home() / "workspace/helix-eval/logs/extension-round3-2026-12-02/charts_data"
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
XFER_C = "#6A9E7F"   # muted green
GREY = "#8A8A8A"
ARM_C = {"base": BASE_C, "clean": CLEAN_C, "xfer": XFER_C, "realtool": XFER_C}
HARNESSES = ["pi-mono", "opencode", "hermes-agent"]
ARMS = ["base", "clean", "xfer"]


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=300)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print(f"wrote charts/{name}.png + .pdf")


ev = read_csv(DATA / "eval_summary.csv")
ev_idx = {(r["harness"], r["arm"]): r for r in ev}
x = np.arange(len(HARNESSES))
w = 0.26

# ---------- fig1: Eval Pass@1 by harness x arm ----------
fig, ax = plt.subplots(figsize=(6.8, 3.9))
for i, arm in enumerate(ARMS):
    rates = [100 * float(ev_idx[(h, arm)]["rate"]) for h in HARNESSES]
    lo = [100 * float(ev_idx[(h, arm)]["ci_lo"]) for h in HARNESSES]
    hi = [100 * float(ev_idx[(h, arm)]["ci_hi"]) for h in HARNESSES]
    pos = x + (i - 1) * w
    ax.bar(pos, rates, w, color=ARM_C[arm], edgecolor="white", label=arm)
    ax.errorbar(pos, rates,
                yerr=[[r - l for r, l in zip(rates, lo)], [h - r for r, h in zip(rates, hi)]],
                fmt="none", ecolor="black", elinewidth=0.9, capsize=3)
    for p, h in zip(pos, HARNESSES):
        row = ev_idx[(h, arm)]
        ax.text(p, 100 * float(row["ci_hi"]) + 2.0, f"{row['pass']}/{row['scored']}",
                ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x)
ax.set_xticklabels(HARNESSES)
ax.set_ylabel("Pass@1 (%)")
ax.set_ylim(0, 112)
ax.set_title("Eval Pass@1 by harness, held3+held4 (30 tasks), fresh runs")
ax.legend(frameon=False)
save(fig, "fig1_eval_pass1_by_harness")

# ---------- fig2: Eval text-only rate by harness x arm ----------
fig, ax = plt.subplots(figsize=(6.8, 3.9))
for i, arm in enumerate(ARMS):
    rates = [100 * float(ev_idx[(h, arm)]["text_only_rate"]) for h in HARNESSES]
    lo = [100 * float(ev_idx[(h, arm)]["to_ci_lo"]) for h in HARNESSES]
    hi = [100 * float(ev_idx[(h, arm)]["to_ci_hi"]) for h in HARNESSES]
    pos = x + (i - 1) * w
    ax.bar(pos, rates, w, color=ARM_C[arm], edgecolor="white", label=arm)
    ax.errorbar(pos, rates,
                yerr=[[r - l for r, l in zip(rates, lo)], [h - r for r, h in zip(rates, hi)]],
                fmt="none", ecolor="black", elinewidth=0.9, capsize=3)
    for p, h in zip(pos, HARNESSES):
        row = ev_idx[(h, arm)]
        ax.text(p, 100 * float(row["to_ci_hi"]) + 2.0, f"{row['text_only']}/{row['scored']}",
                ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x)
ax.set_xticklabels(HARNESSES)
ax.set_ylabel("Text-only rate (%)")
ax.set_ylim(0, 112)
ax.set_title("Eval text-only rate (0 tool calls) by harness, held3+held4")
ax.legend(frameon=False)
save(fig, "fig2_eval_textonly_by_harness")

# ---------- fig3: collection on lcb train tasks (round 1 + round 2) ----------
coll1 = read_csv(R3DATA / "collect_summary.csv")
coll2 = read_csv(DATA / "collect2_summary.csv")
coll_idx = {(r["harness"], r["arm"]): r for r in coll1 + coll2}
coll_arms = [("base", "base (r1)"), ("clean", "clean (r1)"), ("realtool", "realtool (r2)")]
xh = np.arange(2)
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.6), sharey=True)
for ax, metric, title in ((axes[0], "rate", "Pass@1 (%)"),
                          (axes[1], "text_only_rate", "Text-only rate (%)")):
    for i, (arm, label) in enumerate(coll_arms):
        vals = [100 * float(coll_idx[(h, arm)][metric]) for h in ("opencode", "hermes-agent")]
        pos = xh + (i - 1) * w
        ax.bar(pos, vals, w, color=ARM_C[arm], edgecolor="white", label=label)
        for p, h in zip(pos, ("opencode", "hermes-agent")):
            row = coll_idx[(h, arm)]
            k = row["pass"] if metric == "rate" else row["text_only"]
            ax.text(p, 100 * float(row[metric]) + 2.0, f"{k}/{row['scored']}",
                    ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(xh)
    ax.set_xticklabels(["opencode", "hermes-agent"])
    ax.set_title(title)
    ax.set_ylim(0, 112)
axes[0].set_ylabel("%")
axes[0].legend(frameon=False)
fig.suptitle("Trace collection on 20 lcb TRAIN tasks (not an eval)", fontsize=10)
save(fig, "fig3_collect_by_harness")

# ---------- fig4: heatmap per-task eval outcomes ----------
ev_pt = read_csv(DATA / "eval_per_task.csv")
tasks = sorted({r["task_id"] for r in ev_pt})
cols = [(h, a) for h in HARNESSES for a in ARMS]
mat = np.full((len(tasks), len(cols)), np.nan)
tidx = {t: i for i, t in enumerate(tasks)}
for r in ev_pt:
    for a in ARMS:
        j = cols.index((r["harness"], a))
        v = r[a]
        mat[tidx[r["task_id"]], j] = 1.0 if v == "PASS" else (0.0 if v == "FAIL" else -1.0)
cmap = ListedColormap(["#D9D9D9", "#E8DCC8", "#5B7CA6"])
fig, ax = plt.subplots(figsize=(7.4, 7.2))
ax.imshow(mat, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(len(cols)))
ax.set_xticklabels([f"{h.replace('hermes-agent', 'hermes')}\n{a}" for h, a in cols], fontsize=6.5)
ax.set_yticks(range(len(tasks)))
ax.set_yticklabels([t.replace("held3_", "h3_").replace("held4_", "h4_") for t in tasks], fontsize=6.5)
ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(tasks), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.6)
ax.tick_params(which="minor", length=0)
ax.set_title("Per-task eval outcome (held3+held4): PASS / FAIL / INFRA")
ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS"),
                   Patch(facecolor="#E8DCC8", label="FAIL"),
                   Patch(facecolor="#D9D9D9", label="INFRA")],
          loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=False)
save(fig, "fig4_heatmap_eval_per_task")

# ---------- fig5: heatmap round-2 collection outcomes ----------
c2_pt = read_csv(DATA / "collect2_per_task.csv")
lcb_tasks = sorted({r["task_id"] for r in c2_pt})
ccols = ["opencode", "hermes-agent"]
cmat = np.full((len(lcb_tasks), len(ccols)), np.nan)
ctidx = {t: i for i, t in enumerate(lcb_tasks)}
for r in c2_pt:
    j = ccols.index(r["harness"])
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
fig, ax = plt.subplots(figsize=(4.6, 6.4))
ax.imshow(cmat, cmap=cmap2, vmin=-1, vmax=2, aspect="auto")
ax.set_xticks(range(len(ccols)))
ax.set_xticklabels([f"{h}\nrealtool" for h in ccols], fontsize=7.5)
ax.set_yticks(range(len(lcb_tasks)))
ax.set_yticklabels(lcb_tasks, fontsize=6.5)
ax.set_xticks(np.arange(-0.5, len(ccols), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(lcb_tasks), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.6)
ax.tick_params(which="minor", length=0)
ax.set_title("Round-2 collection outcomes per lcb train task")
ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS + tools (SFT yield)"),
                   Patch(facecolor="#C9B18C", label="FAIL + tools"),
                   Patch(facecolor="#F0E6D2", label="text-only FAIL"),
                   Patch(facecolor="#D9D9D9", label="INFRA")],
          loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=2, frameon=False)
save(fig, "fig5_heatmap_collect2_per_task")

# ---------- fig6: training loss xfer (+ clean overlay on SFT) ----------
train_x = read_csv(DATA / "training_loss_xfer.csv")
train_c = read_csv(R3DATA / "training_loss_clean.csv")
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=False)
fig.subplots_adjust(wspace=0.45)
for ax, stage in zip(axes, ("sft", "dpo")):
    rows = [r for r in train_x if r["stage"] == stage]
    steps = [int(r["step"]) for r in rows]
    loss = [float(r["loss"]) for r in rows]
    lr = [float(r["learning_rate"]) for r in rows]
    ax.plot(steps, loss, color=XFER_C, marker="o", markersize=4, linewidth=1.4,
            label="xfer training loss")
    if stage == "sft":
        crows = [r for r in train_c if r["stage"] == "sft"]
        ax.plot([int(r["step"]) for r in crows], [float(r["loss"]) for r in crows],
                color=CLEAN_C, marker="s", markersize=3.5, linewidth=1.1,
                linestyle="--", label="clean SFT loss (2026-11-20)")
    ax.set_xlabel("step")
    ax.set_ylabel("loss")
    ax.set_title(f"{stage.upper()} stage")
    ax2 = ax.twinx()
    ax2.plot(steps, lr, color=GREY, linestyle="--", linewidth=1.1, label="learning rate")
    ax2.set_ylabel("learning rate", fontsize=8)
    ax2.tick_params(labelsize=7)
    ax2.spines["top"].set_visible(False)
    ax.legend(frameon=False, fontsize=7, loc="upper right")
fig.suptitle("helix-lora-xfer training loss vs step (LR twin axis)", fontsize=9)
save(fig, "fig6_training_loss_xfer")

# ---------- fig7/fig8: paired win/loss per harness ----------
paired = read_csv(DATA / "eval_paired.csv")
outcome_color = {"xfer_win": XFER_C, "base_win": BASE_C, "clean_win": CLEAN_C,
                 "both_pass": "#B9C4D4", "both_fail": "#E8DCC8",
                 "infra_excluded": "#D9D9D9"}
ev_pt_idx = {(r["harness"], r["task_id"]): r for r in ev_pt}
for pair, other, fname in (("xfer_vs_base", "base", "fig7_paired_xfer_vs_base"),
                           ("xfer_vs_clean", "clean", "fig8_paired_xfer_vs_clean")):
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 7.0), sharey=True)
    for ax, h in zip(axes, HARNESSES):
        rows = [r for r in paired if r["harness"] == h and r["pair"] == pair]
        rows.sort(key=lambda r: r["task_id"])
        y = np.arange(len(rows))
        for yy, r in zip(y, rows):
            ax.scatter([0], [yy], s=80, marker="s",
                       color=outcome_color[r["outcome"]], edgecolor="black", linewidth=0.5)
            pt = ev_pt_idx[(h, r["task_id"])]
            ax.text(0.18, yy, f"{other} {pt[other + '_tools']}t / xfer {pt['xfer_tools']}t",
                    va="center", fontsize=6)
        ax.set_xlim(-0.4, 1.7)
        ax.set_xticks([])
        ax.set_yticks(y)
        if ax is axes[0]:
            ax.set_yticklabels([r["task_id"].replace("held3_", "h3_").replace("held4_", "h4_")
                                for r in rows], fontsize=6.5)
        ax.invert_yaxis()
        ax.set_title(h, fontsize=9)
    axes[0].legend(handles=[Patch(facecolor=XFER_C, edgecolor="black", label="xfer win"),
                            Patch(facecolor=ARM_C[other], edgecolor="black", label=f"{other} win"),
                            Patch(facecolor="#B9C4D4", edgecolor="black", label="both PASS"),
                            Patch(facecolor="#E8DCC8", edgecolor="black", label="both FAIL")],
                   loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=2, frameon=False)
    fig.suptitle(f"Per-task paired outcomes: xfer vs {other} (tool counts shown)", fontsize=10)
    save(fig, fname)

print("done")
