#!/usr/bin/env python3
"""Independent analysis for HELIX extension round-3 (2026-12-02).

Recomputes everything from raw result.json files (never from summary files):
  - Path A: 2 new pi-mono repeats (R4, R5) of clean vs base on 30 held3+held4
    tasks + historical O2/O1/R3 recomputed from their raw trees -> 5-run
    picture. Verdicts per DESIGN A2/A3 (no cherry-picking; pooled 5-run
    descriptive only with repeat-correlation caveat; multiplicity note for
    any single-run p<0.05).
  - Path B: trace collection on 20 lcb train tasks x opencode/hermes-agent
    x base/clean (80 cells) + extraction yield from data-xfer-new/ ->
    yield-gate verdict per DESIGN B3 (>=6 new SFT required; below -> STOP
    before training). No training and no eval were run (gate failed).
  - Training metrics: clean adapter historical loss history (saved data
    file) exported to CSV for the loss-curve figure. No xfer training
    happened, so no xfer loss curve exists (stated plainly).

Statistics: Wilson 95% CI; McNemar exact two-sided (exploratory).
Outputs: summary.json, summary.md, chart-data CSVs in charts_data/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

EV = Path(__file__).resolve().parent
HELIX = Path.home() / "workspace/helix-eval"
THUC = HELIX / "logs/improvement-6usd-2026-11-20"
R3 = HELIX / "logs/r3-repeat-2026-11-25"
CLEAN_TRAIN_RUN = THUC / "o2-clean-retrain/training_runs/20261120T134052-b464f60f"

Z95 = 1.959963984540054


def wilson(k: int, n: int):
    if n == 0:
        return (None, None, None)
    p = k / n
    denom = 1 + Z95 * Z95 / n
    centre = (p + Z95 * Z95 / (2 * n)) / denom
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / denom
    return (p, max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int):
    """Two-sided exact McNemar. b=clean-only wins, c=base-only wins."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    s = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * s)


def load_runs(root: Path):
    """result.json files under root (skips .attempt dirs)."""
    out = {}
    for p in sorted(root.glob("*/result.json")):
        if ".attempt" in p.parent.name:
            continue
        rec = json.loads(p.read_text())
        out[rec["task_id"]] = rec
    return out


def arm_stats(recs: dict, task_ids: list):
    k = n = infra = text_only = 0
    for t in task_ids:
        r = recs[t]
        if r["classification"] == "INFRA":
            infra += 1
            continue
        n += 1
        if r["classification"] == "PASS":
            k += 1
        if r["harness"]["n_tool_calls"] == 0:
            text_only += 1
    return {"pass": k, "scored": n, "infra": infra, "text_only": text_only}


def paired(base: dict, clean: dict, task_ids: list):
    rows = []
    b = c = 0
    for t in task_ids:
        rb, rc = base[t], clean[t]
        if rb["classification"] == "INFRA" or rc["classification"] == "INFRA":
            outcome = "infra_excluded"
        else:
            pb = rb["classification"] == "PASS"
            pc = rc["classification"] == "PASS"
            if pc and not pb:
                outcome = "clean_win"
                b += 1
            elif pb and not pc:
                outcome = "base_win"
                c += 1
            elif pb and pc:
                outcome = "both_pass"
            else:
                outcome = "both_fail"
        rows.append({
            "task_id": t,
            "base": rb["classification"],
            "clean": rc["classification"],
            "outcome": outcome,
            "base_tools": rb["harness"]["n_tool_calls"],
            "clean_tools": rc["harness"]["n_tool_calls"],
        })
    return {"rows": rows, "clean_only_wins": b, "base_only_wins": c,
            "mcnemar_p": mcnemar_exact(b, c)}


def with_ci(st):
    p, lo, hi = wilson(st["pass"], st["scored"])
    tp, tlo, thi = wilson(st["text_only"], st["scored"])
    return {**st, "pass_rate": p, "pass_ci95": [lo, hi],
            "text_only_rate": tp, "text_only_ci95": [tlo, thi]}


def main():
    summary = {"generated_from": "raw result.json trees (see RUN_REGISTRY.md)",
               "design": "DESIGN.md pre-registered 2026-12-02 (extension-round3-prep)"}

    held34 = (EV / "tasks_held34.txt").read_text().strip().split(",")
    lcb = (EV / "tasks_lcb.txt").read_text().strip().split(",")
    assert len(held34) == 30 and len(lcb) == 20

    # ---------- Path A: 5 pi-mono repeats ----------
    run_trees = [
        ("O2_2026-11-20", THUC / "o2-clean-retrain/runs/pi-mono"),
        ("O1_2026-11-20", THUC / "o1-repeats/runs-repeat/pi-mono"),
        ("R3_2026-11-25", R3 / "runs-r3/pi-mono"),
        ("R4_2026-12-02", EV / "runs/pathA/R4/pi-mono"),
        ("R5_2026-12-02", EV / "runs/pathA/R5/pi-mono"),
    ]
    pathA = {"runs": {}}
    pooled = {"base": {"pass": 0, "scored": 0, "text_only": 0},
              "clean": {"pass": 0, "scored": 0, "text_only": 0}}
    per_task_rows = []
    clean_ge_base_runs = 0
    sig_runs = []
    for label, tree in run_trees:
        base = load_runs(tree / "base")
        clean = load_runs(tree / "clean")
        bs, cs = arm_stats(base, held34), arm_stats(clean, held34)
        pr = paired(base, clean, held34)
        pathA["runs"][label] = {
            "base": with_ci(bs), "clean": with_ci(cs),
            "mcnemar_p": pr["mcnemar_p"],
            "clean_only_wins": pr["clean_only_wins"],
            "base_only_wins": pr["base_only_wins"],
            "clean_minus_base_pass": cs["pass"] - bs["pass"],
        }
        if cs["pass"] >= bs["pass"]:
            clean_ge_base_runs += 1
        if pr["mcnemar_p"] < 0.05:
            sig_runs.append(label)
        for arm, st in (("base", bs), ("clean", cs)):
            for kk in ("pass", "scored", "text_only"):
                pooled[arm][kk] += st[kk]
        for r in pr["rows"]:
            per_task_rows.append({"run": label, **r})
    for arm in ("base", "clean"):
        pooled[arm] = with_ci(pooled[arm])
    pathA["pooled_5runs_descriptive"] = pooled
    pathA["clean_ge_base_in_runs"] = f"{clean_ge_base_runs}/5"
    r4 = pathA["runs"]["R4_2026-12-02"]
    r5 = pathA["runs"]["R5_2026-12-02"]
    pathA["criteria_A3"] = {
        "clean_ge_base_at_least_4_of_5": clean_ge_base_runs >= 4,
        "clean_textonly_le_1_in_R4": r4["clean"]["text_only"] <= 1,
        "clean_textonly_le_1_in_R5": r5["clean"]["text_only"] <= 1,
        "runs_with_p_lt_0.05": sig_runs,
        "multiplicity_note": ("any single-run p<0.05 is 1 of 5 tests (DESIGN A2); "
                              "pooled 5-run counts share the same 30 tasks and are "
                              "descriptive only — no p<0.05 claim from pooled"),
    }
    a3 = pathA["criteria_A3"]
    if a3["clean_ge_base_at_least_4_of_5"] and a3["clean_textonly_le_1_in_R4"] and a3["clean_textonly_le_1_in_R5"]:
        pathA["verdict"] = ("clean's tool-use behaviour on pi-mono is repeatable "
                            "(direction consistent in >=4/5 runs; clean text-only <=1/30 in R4 and R5)")
    else:
        pathA["verdict"] = "pre-registered A3 criteria NOT fully met (see criteria_A3)"
    summary["pathA_pimono_5repeats"] = pathA

    # ---------- Path B: collection + yield gate ----------
    collect = {}
    collect_rows = []
    for harness in ("opencode", "hermes-agent"):
        collect[harness] = {}
        for arm in ("base", "clean"):
            recs = load_runs(EV / "runs/pathB/collect" / harness / arm)
            st = arm_stats(recs, lcb)
            pass_tools = sum(1 for t in lcb
                             if recs[t]["classification"] == "PASS"
                             and recs[t]["harness"]["n_tool_calls"] >= 1)
            collect[harness][arm] = {**with_ci(st), "pass_with_tools": pass_tools}
            for t in lcb:
                r = recs[t]
                collect_rows.append({
                    "harness": harness, "arm": arm, "task_id": t,
                    "classification": r["classification"],
                    "n_tool_calls": r["harness"]["n_tool_calls"],
                    "steps": r["harness"]["steps"],
                })
    new_sft = [json.loads(l) for l in (EV / "data-xfer-new/sft_data.jsonl").read_text().splitlines() if l.strip()]
    new_dpo = [json.loads(l) for l in (EV / "data-xfer-new/dpo_pairs.jsonl").read_text().splitlines() if l.strip()]
    sft_by_harness = {}
    for r in new_sft:
        sft_by_harness[r["harness_source"]] = sft_by_harness.get(r["harness_source"], 0) + 1
    gate_threshold = 6
    gate_passed = len(new_sft) >= gate_threshold
    summary["pathB_collection"] = {
        "by_harness_arm": collect,
        "extracted_new_sft": len(new_sft),
        "extracted_new_sft_by_harness": sft_by_harness,
        "extracted_new_dpo": len(new_dpo),
        "yield_gate_threshold_new_sft": gate_threshold,
        "yield_gate_passed": gate_passed,
        "verdict": ("gate passed -> proceed to training" if gate_passed else
                    "STOPPED at yield gate (DESIGN B3): fewer than 6 new SFT from "
                    "opencode+hermes-agent on train tasks; no training, no eval. "
                    "Reported as a finding about the harness-side bottleneck."),
        "training_run": None,
        "eval_run": None,
    }

    # ---------- Training metrics (clean historical; no xfer training) ----------
    loss_hist = json.loads((CLEAN_TRAIN_RUN / "loss_history.json").read_text())
    train_rows = []
    for row in loss_hist:
        if "loss" in row:
            train_rows.append({
                "stage": row.get("stage"), "step": row.get("step"),
                "epoch": row.get("epoch"), "loss": row.get("loss"),
                "learning_rate": row.get("learning_rate"),
                "grad_norm": row.get("grad_norm"),
            })
    summary["training_metrics"] = {
        "clean_historical": {
            "source": str(CLEAN_TRAIN_RUN / "loss_history.json"),
            "n_logged_steps": len(train_rows),
            "stages": sorted({r["stage"] for r in train_rows}),
        },
        "xfer": None,
        "note": ("helix-lora-xfer was NOT trained (yield gate failed, DESIGN B3), "
                 "so no xfer per-step training metrics exist. The clean adapter's "
                 "historical per-step metrics are exported to charts_data/ for the "
                 "loss-curve figure."),
    }

    (EV / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    # ---------- chart-data CSVs ----------
    cd = EV / "charts_data"
    cd.mkdir(exist_ok=True)
    with open(cd / "pimono_5repeats.csv", "w") as f:
        f.write("run,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate\n")
        for label, _ in run_trees:
            for arm in ("base", "clean"):
                s = pathA["runs"][label][arm]
                f.write(f"{label},{arm},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                        f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                        f"{s['text_only']},{s['text_only_rate']:.4f}\n")
    with open(cd / "pimono_per_task.csv", "w") as f:
        f.write("run,task_id,base,clean,outcome,base_tools,clean_tools\n")
        for r in per_task_rows:
            f.write(f"{r['run']},{r['task_id']},{r['base']},{r['clean']},{r['outcome']},"
                    f"{r['base_tools']},{r['clean_tools']}\n")
    with open(cd / "collect_summary.csv", "w") as f:
        f.write("harness,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate,pass_with_tools\n")
        for h in ("opencode", "hermes-agent"):
            for arm in ("base", "clean"):
                s = collect[h][arm]
                f.write(f"{h},{arm},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                        f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                        f"{s['text_only']},{s['text_only_rate']:.4f},{s['pass_with_tools']}\n")
    with open(cd / "collect_per_task.csv", "w") as f:
        f.write("harness,arm,task_id,classification,n_tool_calls,steps\n")
        for r in collect_rows:
            f.write(f"{r['harness']},{r['arm']},{r['task_id']},{r['classification']},"
                    f"{r['n_tool_calls']},{r['steps']}\n")
    with open(cd / "training_loss_clean.csv", "w") as f:
        f.write("stage,step,epoch,loss,learning_rate,grad_norm\n")
        for r in train_rows:
            f.write(f"{r['stage']},{r['step']},{r['epoch']},{r['loss']},"
                    f"{r['learning_rate']},{r['grad_norm']}\n")

    # ---------- summary.md ----------
    def fmt(s):
        return (f"{s['pass']}/{s['scored']} ({100*s['pass_rate']:.1f}%, "
                f"95% CI {100*s['pass_ci95'][0]:.1f}-{100*s['pass_ci95'][1]:.1f})")

    lines = ["# HELIX extension round-3 — summary (recomputed from raw outputs)", ""]
    lines.append("## Path A — pi-mono, held3+held4 (30 tasks), 5 repeats (O2, O1, R3, R4, R5)")
    for label, _ in run_trees:
        r = pathA["runs"][label]
        lines.append(f"- **{label}**: base {fmt(r['base'])}, text-only "
                     f"{r['base']['text_only']}/{r['base']['scored']}; clean {fmt(r['clean'])}, "
                     f"text-only {r['clean']['text_only']}/{r['clean']['scored']}; "
                     f"McNemar exact p={r['mcnemar_p']:.4f} (clean-only wins "
                     f"{r['clean_only_wins']}, base-only wins {r['base_only_wins']}).")
    lines.append(f"- Pooled 5 runs (descriptive only, shared tasks): base "
                 f"{pooled['base']['pass']}/{pooled['base']['scored']}, clean "
                 f"{pooled['clean']['pass']}/{pooled['clean']['scored']}, "
                 f"clean text-only {pooled['clean']['text_only']}.")
    lines.append(f"- **Verdict (DESIGN A3): {pathA['verdict']}**")
    lines.append(f"- Multiplicity: {a3['multiplicity_note']}; runs with p<0.05: {sig_runs or 'none'}.")
    lines.append("")
    lines.append("## Path B — trace collection on 20 lcb train tasks (opencode + hermes-agent, base + clean)")
    for h in ("opencode", "hermes-agent"):
        for arm in ("base", "clean"):
            s = collect[h][arm]
            lines.append(f"- **{h}/{arm}**: {fmt(s)}, text-only "
                         f"{s['text_only']}/{s['scored']}, PASS+tools {s['pass_with_tools']}.")
    lines.append(f"- Extracted (shim-verified): {len(new_sft)} new SFT "
                 f"({sft_by_harness}), {len(new_dpo)} new DPO.")
    lines.append(f"- **Yield gate (DESIGN B3, >= {gate_threshold} new SFT): "
                 f"{'PASSED' if gate_passed else 'FAILED'} — "
                 f"{summary['pathB_collection']['verdict']}**")
    lines.append("")
    lines.append("## Training metrics")
    lines.append(f"- Clean historical: {len(train_rows)} logged steps exported to "
                 f"charts_data/training_loss_clean.csv.")
    lines.append(f"- {summary['training_metrics']['note']}")
    (EV / "summary.md").write_text("\n".join(lines) + "\n")

    print(json.dumps({
        "pathA": {label: {"base": f"{pathA['runs'][label]['base']['pass']}/{pathA['runs'][label]['base']['scored']}",
                          "clean": f"{pathA['runs'][label]['clean']['pass']}/{pathA['runs'][label]['clean']['scored']}",
                          "base_textonly": pathA["runs"][label]["base"]["text_only"],
                          "clean_textonly": pathA["runs"][label]["clean"]["text_only"],
                          "mcnemar_p": round(pathA["runs"][label]["mcnemar_p"], 4)}
                  for label, _ in run_trees},
        "pooled5": {a: f"{pooled[a]['pass']}/{pooled[a]['scored']}" for a in ("base", "clean")},
        "pathA_verdict": pathA["verdict"],
        "pathB_collect": {f"{h}/{a}": f"{collect[h][a]['pass']}/{collect[h][a]['scored']} "
                                       f"(PASS+tools {collect[h][a]['pass_with_tools']})"
                          for h in ("opencode", "hermes-agent") for a in ("base", "clean")},
        "new_sft": len(new_sft), "new_dpo": len(new_dpo),
        "gate_passed": gate_passed,
    }, indent=2))


if __name__ == "__main__":
    main()
