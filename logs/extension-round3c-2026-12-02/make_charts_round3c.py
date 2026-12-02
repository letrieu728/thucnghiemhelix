#!/usr/bin/env python3
"""Paper-style charts for HELIX extension round-3c fix round (2026-12-02).

Reads ONLY saved CSVs (charts_data/ written by analyze_round3c.py from raw
result.json trees, plus reference CSVs from the round-3 / round-3b evidence
dirs) and renders each chart as 300-dpi PNG + PDF into charts/. Style
matches the previous rounds (serif, muted palette).

Figures:
  fig1  Training loss vs step: xfer2 SFT (+ clean & xfer overlays) and DPO,
        LR twin axis (line chart)
  fig2  Pass@1 across eval repeats r1/r2 per harness x arm (stability
        lines; round-3b xfer single-run point as reference)
  fig3  Heatmap: per-task eval pass counts pooled over 2 repeats
        (30 tasks x harness x arm {base, xfer, xfer2})
  fig4  Heatmap: round-3 collection outcomes per lcb task x harness/arm-method
  fig5  Eval Pass@1 by harness x arm, pooled 2 repeats (Wilson 95% CI,
        per-repeat points overlaid)
  fig6  Eval text-only rate by harness x arm, pooled (Wilson 95% CI,
        per-repeat points overlaid)
  fig7  Per-task paired outcomes xfer2 vs xfer (pooled pass counts)
  fig8  Per-task paired outcomes xfer2 vs base (pooled pass counts)
  fig9  Collection yield: NEW SFT/DPO by harness x arm/method (round 3)
        with cumulative multi-harness SFT vs round-3b's 13 and gate line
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
R3BDATA = Path.home() / "workspace/helix-eval/logs/extension-round3b-2026-12-02/charts_data"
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
XFER2_C = "#8E6BA8"  # muted purple
GREY = "#8A8A8A"
ARM_C = {"base": BASE_C, "clean": CLEAN_C, "xfer": XFER_C, "xfer2": XFER2_C}
HARNESSES = ["pi-mono", "opencode", "hermes-agent"]
ARMS = ["base", "xfer", "xfer2"]


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=300)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print(f"wrote charts/{name}.png + .pdf")


has_eval = (DATA / "eval_summary.csv").exists()
has_train = (DATA / "training_loss_xfer2.csv").exists() and \
    len(read_csv(DATA / "training_loss_xfer2.csv")) > 0

# ---------- fig1: training loss xfer2 (+ clean & xfer overlays) ----------
if has_train:
    train2 = read_csv(DATA / "training_loss_xfer2.csv")
    train_x = read_csv(R3BDATA / "training_loss_xfer.csv")
    train_c = read_csv(R3DATA / "training_loss_clean.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4), sharey=False)
    fig.subplots_adjust(wspace=0.45)
    for ax, stage in zip(axes, ("sft", "dpo")):
        rows = [r for r in train2 if r["stage"] == stage]
        steps = [int(r["step"]) for r in rows]
        loss = [float(r["loss"]) for r in rows]
        lr = [float(r["learning_rate"]) for r in rows]
        ax.plot(steps, loss, color=XFER2_C, marker="o", markersize=4, linewidth=1.5,
                label="xfer2 training loss")
        if stage == "sft":
            xrows = [r for r in train_x if r["stage"] == "sft"]
            ax.plot([int(r["step"]) for r in xrows], [float(r["loss"]) for r in xrows],
                    color=XFER_C, marker="^", markersize=3.5, linewidth=1.1,
                    linestyle="--", label="xfer SFT loss (round-3b)")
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
    fig.suptitle("helix-lora-xfer2 training loss vs step (LR twin axis)", fontsize=9)
    save(fig, "fig1_training_loss_xfer2")

if has_eval:
    ev = read_csv(DATA / "eval_summary.csv")
    ev_idx = {(r["harness"], r["repeat"], r["arm"]): r for r in ev}
    ev_pt = read_csv(DATA / "eval_per_task.csv")

    # ---------- fig2: Pass@1 across repeats (stability lines) ----------
    r3b_ev = {(r["harness"], r["arm"]): r for r in read_csv(R3BDATA / "eval_summary.csv")}
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.6), sharey=True)
    for ax, h in zip(axes, HARNESSES):
        for arm in ARMS:
            ys = [100 * float(ev_idx[(h, rep, arm)]["rate"]) for rep in ("r1", "r2")]
            ax.plot([1, 2], ys, color=ARM_C[arm], marker="o", markersize=5,
                    linewidth=1.5, label=arm)
            for xx, rep in zip((1, 2), ("r1", "r2")):
                row = ev_idx[(h, rep, arm)]
                ax.text(xx, 100 * float(row["rate"]) + 3.0, f"{row['pass']}/{row['scored']}",
                        ha="center", va="bottom", fontsize=7)
        if (h, "xfer") in r3b_ev:
            y3b = 100 * float(r3b_ev[(h, "xfer")]["rate"])
            ax.scatter([0.55], [y3b], color=XFER_C, marker="D", s=42,
                       edgecolor="black", linewidth=0.6, zorder=5)
            ax.text(0.55, y3b + 3.0, "3b", ha="center", va="bottom", fontsize=7)
        ax.set_xticks([1, 2])
        ax.set_xticklabels(["repeat 1", "repeat 2"])
        ax.set_xlim(0.3, 2.3)
        ax.set_title(h, fontsize=9)
        ax.set_ylim(0, 112)
    axes[0].set_ylabel("Pass@1 (%)")
    axes[0].legend(frameon=False, fontsize=7.5)
    fig.suptitle("Pass@1 stability across the two eval repeats (diamond = round-3b xfer, single run)",
                 fontsize=9)
    save(fig, "fig2_pass1_repeats")

    # ---------- fig3: heatmap per-task eval pass counts (pooled) ----------
    tasks = sorted({r["task_id"] for r in ev_pt})
    cols = [(h, a) for h in HARNESSES for a in ARMS]
    mat = np.full((len(tasks), len(cols)), np.nan)
    tidx = {t: i for i, t in enumerate(tasks)}
    for r in ev_pt:
        for a in ARMS:
            j = cols.index((r["harness"], a))
            i = tidx[r["task_id"]]
            v = 1.0 if r[a] == "PASS" else 0.0
            mat[i, j] = v if np.isnan(mat[i, j]) else mat[i, j] + v
    cmap = ListedColormap(["#E8DCC8", "#9DB4D0", "#5B7CA6"])
    fig, ax = plt.subplots(figsize=(7.4, 7.2))
    ax.imshow(mat, cmap=cmap, vmin=0, vmax=2, aspect="auto")
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([f"{h.replace('hermes-agent', 'hermes')}\n{a}" for h, a in cols], fontsize=6.5)
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t.replace("held3_", "h3_").replace("held4_", "h4_") for t in tasks], fontsize=6.5)
    ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(tasks), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.6)
    ax.tick_params(which="minor", length=0)
    ax.set_title("Per-task eval passes pooled over 2 repeats (held3+held4): 0 / 1 / 2")
    ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS both repeats"),
                       Patch(facecolor="#9DB4D0", label="PASS one repeat"),
                       Patch(facecolor="#E8DCC8", label="PASS none")],
              loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=False)
    save(fig, "fig3_heatmap_eval_per_task")

    # ---------- fig5/fig6: pooled bars with CI + per-repeat points ----------
    x = np.arange(len(HARNESSES))
    w = 0.26
    for metric, ci_lo, ci_hi, kcol, ylabel, title, fname in (
            ("rate", "ci_lo", "ci_hi", "pass", "Pass@1 (%)",
             "Eval Pass@1 by harness, held3+held4, pooled 2 repeats", "fig5_eval_pass1_by_harness"),
            ("text_only_rate", "to_ci_lo", "to_ci_hi", "text_only", "Text-only rate (%)",
             "Eval text-only rate (0 tool calls) by harness, pooled 2 repeats", "fig6_eval_textonly_by_harness")):
        fig, ax = plt.subplots(figsize=(6.8, 3.9))
        for i, arm in enumerate(ARMS):
            rates = [100 * float(ev_idx[(h, "pooled", arm)][metric]) for h in HARNESSES]
            lo = [100 * float(ev_idx[(h, "pooled", arm)][ci_lo]) for h in HARNESSES]
            hi = [100 * float(ev_idx[(h, "pooled", arm)][ci_hi]) for h in HARNESSES]
            pos = x + (i - 1) * w
            ax.bar(pos, rates, w, color=ARM_C[arm], edgecolor="white", label=arm)
            ax.errorbar(pos, rates,
                        yerr=[[r - l for r, l in zip(rates, lo)], [h - r for r, h in zip(rates, hi)]],
                        fmt="none", ecolor="black", elinewidth=0.9, capsize=3)
            for p, h in zip(pos, HARNESSES):
                row = ev_idx[(h, "pooled", arm)]
                ax.text(p, 100 * float(row[ci_hi]) + 2.0, f"{row[kcol]}/{row['scored']}",
                        ha="center", va="bottom", fontsize=7.5)
                for rep, dx, mk in (("r1", -0.045, "o"), ("r2", 0.045, "s")):
                    ax.scatter([p + dx], [100 * float(ev_idx[(h, rep, arm)][metric])],
                               color="black", marker=mk, s=18, zorder=6)
        ax.set_xticks(x)
        ax.set_xticklabels(HARNESSES)
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, 112)
        ax.set_title(title)
        ax.legend(frameon=False)
        save(fig, fname)

    # ---------- fig7/fig8: paired outcomes (pooled pass counts) ----------
    pooled_paired = read_csv(DATA / "eval_paired_pooled.csv")
    ev_pt_idx = {(r["harness"], r["repeat"], r["task_id"]): r for r in ev_pt}
    outcome_color = {"a_win": XFER2_C, "b_win": None, "both_pass": "#B9C4D4",
                     "both_fail": "#E8DCC8", "tie_partial": "#C9B18C"}
    for pair, other, fname in (("xfer2_vs_xfer", "xfer", "fig7_paired_xfer2_vs_xfer"),
                               ("xfer2_vs_base", "base", "fig8_paired_xfer2_vs_base")):
        outcome_color["b_win"] = ARM_C[other]
        fig, axes = plt.subplots(1, 3, figsize=(7.2, 7.0), sharey=True)
        for ax, h in zip(axes, HARNESSES):
            rows = [r for r in pooled_paired if r["harness"] == h and r["pair"] == pair]
            rows.sort(key=lambda r: r["task_id"])
            y = np.arange(len(rows))
            for yy, r in zip(y, rows):
                ax.scatter([0], [yy], s=80, marker="s",
                           color=outcome_color[r["outcome"]], edgecolor="black", linewidth=0.5)
                t_other = sum(int(ev_pt_idx[(h, rep, r["task_id"])][f"{other}_tools"]) for rep in ("r1", "r2"))
                t_x2 = sum(int(ev_pt_idx[(h, rep, r["task_id"])]["xfer2_tools"]) for rep in ("r1", "r2"))
                ax.text(0.18, yy, f"{other} {r['b_passes']}/2 ({t_other}t) / xfer2 {r['a_passes']}/2 ({t_x2}t)",
                        va="center", fontsize=6)
            ax.set_xlim(-0.4, 1.9)
            ax.set_xticks([])
            ax.set_yticks(y)
            if ax is axes[0]:
                ax.set_yticklabels([r["task_id"].replace("held3_", "h3_").replace("held4_", "h4_")
                                    for r in rows], fontsize=6.5)
            ax.invert_yaxis()
            ax.set_title(h, fontsize=9)
        axes[0].legend(handles=[Patch(facecolor=XFER2_C, edgecolor="black", label="xfer2 win (more passes)"),
                                Patch(facecolor=ARM_C[other], edgecolor="black", label=f"{other} win"),
                                Patch(facecolor="#B9C4D4", edgecolor="black", label="both PASS x2"),
                                Patch(facecolor="#C9B18C", edgecolor="black", label="tie 1-1"),
                                Patch(facecolor="#E8DCC8", edgecolor="black", label="both FAIL x2")],
                       loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=2, frameon=False)
        fig.suptitle(f"Per-task paired outcomes (pooled 2 repeats): xfer2 vs {other}", fontsize=10)
        save(fig, fname)

# ---------- fig4: heatmap round-3 collection outcomes ----------
c_pt = read_csv(DATA / "collect3_per_task.csv")
lcb_tasks = sorted({r["task_id"] for r in c_pt})
method_order = ["xfer temp 0.0", "xfer temp 0.7 s1", "xfer temp 0.7 s2",
                "clean temp 0.7 s1", "clean temp 0.7 s2"]
ccols = [(h, m) for h in ("opencode", "hermes-agent") for m in method_order
         if any(r["harness"] == h and r["method"] == m for r in c_pt)]
cmat = np.full((len(lcb_tasks), len(ccols)), np.nan)
ctidx = {t: i for i, t in enumerate(lcb_tasks)}
for r in c_pt:
    j = ccols.index((r["harness"], r["method"]))
    if r["classification"] == "INFRA":
        v = -1.0
    elif r["classification"] == "PASS" and int(r["n_tool_calls"]) >= 1:
        v = 3.0
    elif r["classification"] == "PASS":
        v = 2.0
    elif int(r["n_tool_calls"]) > 0:
        v = 1.0
    else:
        v = 0.0
    cmat[ctidx[r["task_id"]], j] = v
cmap2 = ListedColormap(["#D9D9D9", "#F0E6D2", "#C9B18C", "#9DB4D0", "#5B7CA6"])
fig, ax = plt.subplots(figsize=(7.2, 6.6))
ax.imshow(cmat, cmap=cmap2, vmin=-1, vmax=3, aspect="auto")
ax.set_xticks(range(len(ccols)))
ax.set_xticklabels([f"{h.replace('hermes-agent', 'hermes')}\n{m.replace('temp ', 't')}"
                    for h, m in ccols], fontsize=6)
ax.set_yticks(range(len(lcb_tasks)))
ax.set_yticklabels(lcb_tasks, fontsize=6.5)
ax.set_xticks(np.arange(-0.5, len(ccols), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(lcb_tasks), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.6)
ax.tick_params(which="minor", length=0)
ax.set_title("Round-3 collection outcomes per lcb train task (not an eval)")
ax.legend(handles=[Patch(facecolor="#5B7CA6", label="PASS + tools (SFT candidate)"),
                   Patch(facecolor="#9DB4D0", label="PASS, 0 tools"),
                   Patch(facecolor="#C9B18C", label="FAIL + tools"),
                   Patch(facecolor="#F0E6D2", label="text-only FAIL"),
                   Patch(facecolor="#D9D9D9", label="INFRA")],
          loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=3, frameon=False)
save(fig, "fig4_heatmap_collect3_per_task")

# ---------- fig9: collection yield (new SFT/DPO + cumulative) ----------
yld = read_csv(DATA / "yield_cumulative.csv")
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
# Left: round-3 NEW SFT by harness x arm_tag (stacked by harness)
new_rows = [r for r in yld if r["source"] == "round3_new"]
tags = sorted({r["arm_tag"] for r in new_rows},
              key=lambda t: ["xfer-t0", "xfer07-s1", "xfer07-s2", "clean07-s1", "clean07-s2"].index(t)
              if t in ("xfer-t0", "xfer07-s1", "xfer07-s2", "clean07-s1", "clean07-s2") else 9)
ax = axes[0]
xpos = np.arange(len(tags))
bottom = np.zeros(len(tags))
for h, color in (("opencode", BASE_C), ("hermes-agent", XFER_C)):
    vals = []
    for t in tags:
        m = [r for r in new_rows if r["arm_tag"] == t and r["harness"] == h]
        vals.append(int(m[0]["sft_new"]) if m else 0)
    ax.bar(xpos, vals, 0.62, bottom=bottom, color=color, edgecolor="white", label=h)
    bottom += np.array(vals)
for xx, tot in zip(xpos, bottom):
    ax.text(xx, tot + 0.3, f"{int(tot)}", ha="center", va="bottom", fontsize=8)
ax.set_xticks(xpos)
ax.set_xticklabels(tags, rotation=20, ha="right", fontsize=7.5)
ax.set_ylabel("NEW SFT (round 3)")
ax.set_title("Round-3 new SFT by arm/method")
ax.legend(frameon=False, fontsize=7.5)
# Right: cumulative multi-harness SFT (round-3b 13 -> + round-3 new), gate line
ax = axes[1]
new_total = sum(int(r["sft_new"]) for r in new_rows)
new_dpo_total = sum(int(r["dpo_new"]) for r in new_rows)
ax.bar([0], [13], 0.55, color=GREY, edgecolor="white", label="round-3b cumulative (13)")
ax.bar([0], [new_total], 0.55, bottom=[13], color=XFER2_C, edgecolor="white",
       label=f"round-3 new ({new_total})")
ax.axhline(23, color="black", linestyle="--", linewidth=1.1)
ax.text(0.32, 23.4, "gate: cumulative >= 23", fontsize=7.5)
ax.text(0, 13 + new_total + 0.6, f"{13 + new_total}", ha="center", va="bottom", fontsize=9)
ax.set_xticks([0])
ax.set_xticklabels(["multi-harness SFT"])
ax.set_ylabel("SFT examples")
ax.set_title(f"Cumulative SFT (new DPO round 3: {new_dpo_total})")
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
fig.suptitle("Collection yield: round-3 new SFT/DPO and cumulative vs round-3b", fontsize=9)
save(fig, "fig9_yield")

print("done")
