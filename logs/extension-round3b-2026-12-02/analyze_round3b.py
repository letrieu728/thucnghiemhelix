#!/usr/bin/env python3
"""Independent analysis for HELIX extension round-3b (2026-12-02).

Recomputes everything from raw result.json files (never from summary files):
  - Collection round 2 (stage 2a: realtool on 20 lcb x opencode+hermes-agent)
    + round-1 reference (round-3 dir) -> cumulative yield-gate verdict per
    ADDENDUM §2 (round-1 4 + round-2 new >= 6 SFT -> train; stages 2b/2c
    skipped because the gate was met after 2a).
  - Training: helix-lora-xfer per-step metrics (loss_history.json saved by
    the training script) exported to CSV.
  - Eval: 30 held3+held4 x 3 harnesses x 3 arms (base/clean/xfer), fresh
    runs -> Pass@1, text-only, Wilson 95% CI, McNemar exact (xfer-vs-base,
    xfer-vs-clean, clean-vs-base per harness), H-xfer verdicts per
    DESIGN B6.

Statistics: Wilson 95% CI; McNemar exact two-sided (exploratory).
Outputs: summary.json, summary.md, chart-data CSVs in charts_data/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

EV = Path(__file__).resolve().parent
HELIX = Path.home() / "workspace/helix-eval"
R3EV = HELIX / "logs/extension-round3-2026-12-02"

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
    """Two-sided exact McNemar. b=armA-only wins, c=armB-only wins."""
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


def paired2(recs_a: dict, recs_b: dict, task_ids: list, name_a: str, name_b: str):
    rows = []
    a_wins = b_wins = 0
    for t in task_ids:
        ra, rb = recs_a[t], recs_b[t]
        if ra["classification"] == "INFRA" or rb["classification"] == "INFRA":
            outcome = "infra_excluded"
        else:
            pa = ra["classification"] == "PASS"
            pb = rb["classification"] == "PASS"
            if pa and not pb:
                outcome = f"{name_a}_win"
                a_wins += 1
            elif pb and not pa:
                outcome = f"{name_b}_win"
                b_wins += 1
            elif pa and pb:
                outcome = "both_pass"
            else:
                outcome = "both_fail"
        rows.append({
            "task_id": t,
            name_a: ra["classification"],
            name_b: rb["classification"],
            "outcome": outcome,
            f"{name_a}_tools": ra["harness"]["n_tool_calls"],
            f"{name_b}_tools": rb["harness"]["n_tool_calls"],
        })
    return {"rows": rows, f"{name_a}_only_wins": a_wins, f"{name_b}_only_wins": b_wins,
            "mcnemar_p": mcnemar_exact(a_wins, b_wins)}


def with_ci(st):
    p, lo, hi = wilson(st["pass"], st["scored"])
    tp, tlo, thi = wilson(st["text_only"], st["scored"])
    return {**st, "pass_rate": p, "pass_ci95": [lo, hi],
            "text_only_rate": tp, "text_only_ci95": [tlo, thi]}


def main():
    summary = {"generated_from": "raw result.json trees (see RUN_REGISTRY.md)",
               "design": "DESIGN.md (extension-round3-prep) + ADDENDUM.md (extension-round3b), both pre-registered 2026-12-02"}

    held34 = (EV / "tasks_held34.txt").read_text().strip().split(",")
    lcb = (EV / "tasks_lcb.txt").read_text().strip().split(",")
    assert len(held34) == 30 and len(lcb) == 20

    # ---------- Collection round 2 (stage 2a) + round-1 reference ----------
    collect2 = {}
    collect2_rows = []
    for harness in ("opencode", "hermes-agent"):
        recs = load_runs(EV / "runs/collect2a" / harness / "realtool")
        st = arm_stats(recs, lcb)
        pass_tools = sum(1 for t in lcb
                         if recs[t]["classification"] == "PASS"
                         and recs[t]["harness"]["n_tool_calls"] >= 1)
        collect2[harness] = {**with_ci(st), "pass_with_tools": pass_tools}
        for t in lcb:
            r = recs[t]
            collect2_rows.append({
                "harness": harness, "arm": "realtool", "task_id": t,
                "classification": r["classification"],
                "n_tool_calls": r["harness"]["n_tool_calls"],
                "steps": r["harness"]["steps"],
            })
    new2_sft = [json.loads(l) for l in (EV / "data-xfer-new2/sft_data.jsonl").read_text().splitlines() if l.strip()]
    new2_dpo = [json.loads(l) for l in (EV / "data-xfer-new2/dpo_pairs.jsonl").read_text().splitlines() if l.strip()]
    new1_sft = [json.loads(l) for l in (R3EV / "data-xfer-new/sft_data.jsonl").read_text().splitlines() if l.strip()]
    new1_dpo = [json.loads(l) for l in (R3EV / "data-xfer-new/dpo_pairs.jsonl").read_text().splitlines() if l.strip()]
    sft2_by_harness = {}
    for r in new2_sft:
        sft2_by_harness[r["harness_source"]] = sft2_by_harness.get(r["harness_source"], 0) + 1
    cumulative_new_sft = len(new1_sft) + len(new2_sft)
    gate_threshold = 6
    gate_passed = cumulative_new_sft >= gate_threshold
    summary["collection_round2"] = {
        "stage_2a_realtool": collect2,
        "stages_2b_2c": "skipped (cumulative gate met after stage 2a, per ADDENDUM §1 sequential design)",
        "round1_new_sft": len(new1_sft),
        "round1_new_dpo": len(new1_dpo),
        "round2_new_sft": len(new2_sft),
        "round2_new_sft_by_harness": sft2_by_harness,
        "round2_new_dpo": len(new2_dpo),
        "cumulative_new_sft": cumulative_new_sft,
        "yield_gate_threshold": gate_threshold,
        "yield_gate_passed": gate_passed,
        "verdict": ("cumulative gate PASSED after stage 2a -> training proceeded; "
                    "stages 2b/2c (clean temp-0.7 sampling) not needed"
                    if gate_passed else
                    "cumulative gate FAILED after all round-2 stages -> STOP (ADDENDUM §2)"),
    }

    # ---------- Training metrics (xfer) ----------
    train_runs = sorted((EV / "training_runs").glob("*/loss_history.json"))
    train_rows = []
    train_info = None
    if train_runs:
        loss_hist = json.loads(train_runs[-1].read_text())
        for row in loss_hist:
            if row.get("loss") is not None:
                train_rows.append({
                    "stage": row.get("stage"), "step": row.get("step"),
                    "epoch": row.get("epoch"), "loss": row.get("loss"),
                    "learning_rate": row.get("learning_rate"),
                    "grad_norm": row.get("grad_norm"),
                })
        sft_rows = [r for r in train_rows if r["stage"] == "sft"]
        dpo_rows = [r for r in train_rows if r["stage"] == "dpo"]
        train_info = {
            "source": str(train_runs[-1]),
            "run_id": train_runs[-1].parent.name,
            "n_logged_steps": len(train_rows),
            "sft_steps": len(sft_rows),
            "sft_loss_first": sft_rows[0]["loss"] if sft_rows else None,
            "sft_loss_last": sft_rows[-1]["loss"] if sft_rows else None,
            "dpo_steps": len(dpo_rows),
            "dpo_loss_first": dpo_rows[0]["loss"] if dpo_rows else None,
            "dpo_loss_last": dpo_rows[-1]["loss"] if dpo_rows else None,
            "adapter": "helix-lora-xfer (volume helix-adapters)",
            "data": "data-xfer/ (24+5 pi-mono lcb + round-1 4+2 + round-2 new; see data-xfer/manifest.json)",
        }
    summary["training_xfer"] = train_info

    # ---------- Eval: 30 held3+held4 x 3 harnesses x 3 arms ----------
    eval_root = EV / "runs/eval"
    eval_summary = {}
    eval_rows = []
    paired_rows = []
    if eval_root.exists():
        for harness in ("pi-mono", "opencode", "hermes-agent"):
            recs = {arm: load_runs(eval_root / harness / arm)
                    for arm in ("base", "clean", "xfer")}
            stats = {arm: with_ci(arm_stats(recs[arm], held34)) for arm in recs}
            pr_xb = paired2(recs["xfer"], recs["base"], held34, "xfer", "base")
            pr_xc = paired2(recs["xfer"], recs["clean"], held34, "xfer", "clean")
            pr_cb = paired2(recs["clean"], recs["base"], held34, "clean", "base")
            eval_summary[harness] = {
                "arms": stats,
                "xfer_vs_base": {"xfer_only_wins": pr_xb["xfer_only_wins"],
                                 "base_only_wins": pr_xb["base_only_wins"],
                                 "mcnemar_p": pr_xb["mcnemar_p"]},
                "xfer_vs_clean": {"xfer_only_wins": pr_xc["xfer_only_wins"],
                                  "clean_only_wins": pr_xc["clean_only_wins"],
                                  "mcnemar_p": pr_xc["mcnemar_p"]},
                "clean_vs_base": {"clean_only_wins": pr_cb["clean_only_wins"],
                                  "base_only_wins": pr_cb["base_only_wins"],
                                  "mcnemar_p": pr_cb["mcnemar_p"]},
            }
            for t in held34:
                row = {"harness": harness, "task_id": t}
                for arm in ("base", "clean", "xfer"):
                    row[arm] = recs[arm][t]["classification"]
                    row[f"{arm}_tools"] = recs[arm][t]["harness"]["n_tool_calls"]
                    row[f"{arm}_steps"] = recs[arm][t]["harness"]["steps"]
                eval_rows.append(row)
            for pair_name, pr in (("xfer_vs_base", pr_xb), ("xfer_vs_clean", pr_xc),
                                  ("clean_vs_base", pr_cb)):
                for r in pr["rows"]:
                    paired_rows.append({"harness": harness, "pair": pair_name, **r})

        # H-xfer verdicts (DESIGN B6)
        def st(h, a):
            return eval_summary[h]["arms"][a]

        hx = {}
        hx["hermes-agent"] = {
            "textonly_xfer_le_base": st("hermes-agent", "xfer")["text_only"] <= st("hermes-agent", "base")["text_only"],
            "pass_xfer_ge_base": st("hermes-agent", "xfer")["pass"] >= st("hermes-agent", "base")["pass"],
        }
        hx["hermes-agent"]["met"] = all(hx["hermes-agent"].values())
        hx["opencode"] = {
            "textonly_xfer_lt_scored": st("opencode", "xfer")["text_only"] < st("opencode", "xfer")["scored"],
            "pass_xfer_ge_2": st("opencode", "xfer")["pass"] >= 2,
            "floor_note": "base at floor on opencode (text-only 30/30 in the 02/12 completion run)",
        }
        hx["opencode"]["met"] = hx["opencode"]["textonly_xfer_lt_scored"] and hx["opencode"]["pass_xfer_ge_2"]
        hx["pi-mono_no_regression"] = {
            "textonly_xfer_le_1": st("pi-mono", "xfer")["text_only"] <= 1,
            "pass_xfer_ge_base": st("pi-mono", "xfer")["pass"] >= st("pi-mono", "base")["pass"],
        }
        hx["pi-mono_no_regression"]["met"] = all(hx["pi-mono_no_regression"].values())
        eval_summary["H_xfer_criteria_B6"] = hx
    summary["eval_270"] = eval_summary if eval_summary else None

    (EV / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    # ---------- chart-data CSVs ----------
    cd = EV / "charts_data"
    cd.mkdir(exist_ok=True)
    with open(cd / "collect2_summary.csv", "w") as f:
        f.write("harness,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate,pass_with_tools\n")
        for h in ("opencode", "hermes-agent"):
            s = collect2[h]
            f.write(f"{h},realtool,{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                    f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                    f"{s['text_only']},{s['text_only_rate']:.4f},{s['pass_with_tools']}\n")
    with open(cd / "collect2_per_task.csv", "w") as f:
        f.write("harness,arm,task_id,classification,n_tool_calls,steps\n")
        for r in collect2_rows:
            f.write(f"{r['harness']},{r['arm']},{r['task_id']},{r['classification']},"
                    f"{r['n_tool_calls']},{r['steps']}\n")
    with open(cd / "training_loss_xfer.csv", "w") as f:
        f.write("stage,step,epoch,loss,learning_rate,grad_norm\n")
        for r in train_rows:
            f.write(f"{r['stage']},{r['step']},{r['epoch']},{r['loss']},"
                    f"{r['learning_rate']},{r['grad_norm']}\n")
    if eval_rows:
        with open(cd / "eval_summary.csv", "w") as f:
            f.write("harness,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate,to_ci_lo,to_ci_hi\n")
            for h in ("pi-mono", "opencode", "hermes-agent"):
                for arm in ("base", "clean", "xfer"):
                    s = eval_summary[h]["arms"][arm]
                    f.write(f"{h},{arm},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                            f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                            f"{s['text_only']},{s['text_only_rate']:.4f},"
                            f"{s['text_only_ci95'][0]:.4f},{s['text_only_ci95'][1]:.4f}\n")
        with open(cd / "eval_per_task.csv", "w") as f:
            f.write("harness,task_id,base,clean,xfer,base_tools,clean_tools,xfer_tools,base_steps,clean_steps,xfer_steps\n")
            for r in eval_rows:
                f.write(f"{r['harness']},{r['task_id']},{r['base']},{r['clean']},{r['xfer']},"
                        f"{r['base_tools']},{r['clean_tools']},{r['xfer_tools']},"
                        f"{r['base_steps']},{r['clean_steps']},{r['xfer_steps']}\n")
        with open(cd / "eval_paired.csv", "w") as f:
            f.write("harness,pair,task_id,outcome\n")
            for r in paired_rows:
                f.write(f"{r['harness']},{r['pair']},{r['task_id']},{r['outcome']}\n")

    # ---------- summary.md ----------
    def fmt(s):
        return (f"{s['pass']}/{s['scored']} ({100*s['pass_rate']:.1f}%, "
                f"95% CI {100*s['pass_ci95'][0]:.1f}-{100*s['pass_ci95'][1]:.1f})")

    lines = ["# HELIX extension round-3b — summary (recomputed from raw outputs)", ""]
    lines.append("## Collection round 2, stage 2a (realtool, 20 lcb train tasks)")
    for h in ("opencode", "hermes-agent"):
        s = collect2[h]
        lines.append(f"- **{h}/realtool**: {fmt(s)}, text-only "
                     f"{s['text_only']}/{s['scored']}, PASS+tools {s['pass_with_tools']}.")
    lines.append(f"- Round-2 extraction (shim-verified): {len(new2_sft)} new SFT "
                 f"({sft2_by_harness}), {len(new2_dpo)} new DPO. "
                 f"Round-1: {len(new1_sft)} SFT + {len(new1_dpo)} DPO.")
    lines.append(f"- **Cumulative gate (ADDENDUM §2, >= {gate_threshold} new SFT): "
                 f"{cumulative_new_sft} -> {'PASSED' if gate_passed else 'FAILED'} — "
                 f"{summary['collection_round2']['verdict']}**")
    lines.append("")
    lines.append("## Training (helix-lora-xfer)")
    if train_info:
        lines.append(f"- Run {train_info['run_id']}: SFT {train_info['sft_steps']} steps, "
                     f"loss {train_info['sft_loss_first']} -> {train_info['sft_loss_last']}; "
                     f"DPO {train_info['dpo_steps']} steps, "
                     f"loss {train_info['dpo_loss_first']} -> {train_info['dpo_loss_last']}. "
                     f"Per-step metrics in charts_data/training_loss_xfer.csv.")
    else:
        lines.append("- Not trained (gate failed).")
    lines.append("")
    if eval_summary:
        lines.append("## Eval (30 held3+held4, fresh runs, 3 harnesses x 3 arms)")
        for h in ("pi-mono", "opencode", "hermes-agent"):
            e = eval_summary[h]
            for arm in ("base", "clean", "xfer"):
                s = e["arms"][arm]
                lines.append(f"- **{h}/{arm}**: {fmt(s)}, text-only "
                             f"{s['text_only']}/{s['scored']}.")
            lines.append(f"  - McNemar xfer-vs-base p={e['xfer_vs_base']['mcnemar_p']:.4f} "
                         f"(xfer-only {e['xfer_vs_base']['xfer_only_wins']}, base-only "
                         f"{e['xfer_vs_base']['base_only_wins']}); xfer-vs-clean "
                         f"p={e['xfer_vs_clean']['mcnemar_p']:.4f}; clean-vs-base "
                         f"p={e['clean_vs_base']['mcnemar_p']:.4f}.")
        hx = eval_summary["H_xfer_criteria_B6"]
        lines.append(f"- **H-xfer (DESIGN B6): hermes-agent {'MET' if hx['hermes-agent']['met'] else 'NOT MET'}; "
                     f"opencode {'MET' if hx['opencode']['met'] else 'NOT MET'}; "
                     f"pi-mono no-regression {'MET' if hx['pi-mono_no_regression']['met'] else 'NOT MET'}** "
                     f"(details in summary.json).")
    (EV / "summary.md").write_text("\n".join(lines) + "\n")

    print(json.dumps({
        "collect2a": {h: f"{collect2[h]['pass']}/{collect2[h]['scored']} (PASS+tools {collect2[h]['pass_with_tools']})"
                      for h in ("opencode", "hermes-agent")},
        "round2_new_sft": len(new2_sft), "round2_new_dpo": len(new2_dpo),
        "cumulative_new_sft": cumulative_new_sft, "gate_passed": gate_passed,
        "training": train_info,
        "eval": ({h: {a: f"{eval_summary[h]['arms'][a]['pass']}/{eval_summary[h]['arms'][a]['scored']} "
                          f"to={eval_summary[h]['arms'][a]['text_only']}"
                      for a in ("base", "clean", "xfer")}
                  for h in ("pi-mono", "opencode", "hermes-agent")}
                 if eval_summary else None),
        "H_xfer": (eval_summary["H_xfer_criteria_B6"] if eval_summary else None),
    }, indent=2))


if __name__ == "__main__":
    main()
