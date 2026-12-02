#!/usr/bin/env python3
"""Independent analysis for HELIX extension round-3c fix round (2026-12-02).

Recomputes everything from raw result.json files (never from summary files):
  - Collection round 3 (stages 3a xfer temp-0.0, 3b xfer temp-0.7 x2 samples,
    3c clean temp-0.7 x2 samples; 20 lcb train tasks x opencode+hermes-agent)
    -> Pass@1, text-only, PASS+tools per harness x arm/method; extraction
    counts (data-xfer-new3) -> yield-gate verdict per ADDENDUM §2
    (>=10 NEW multi-harness SFT, cumulative >=23 vs round-3b's 13).
  - Training: helix-lora-xfer2 per-step metrics (loss_history.json) -> CSV.
  - Eval: 30 held3+held4 x 3 harnesses x 3 arms (base/xfer/xfer2) x 2 repeats
    -> Pass@1, text-only, Wilson 95% CI per repeat and pooled; McNemar exact
    (xfer2-vs-xfer, xfer2-vs-base per harness, per repeat + pooled with
    repeat-correlation caveat); criteria verdicts per ADDENDUM §4.

Statistics: Wilson 95% CI; McNemar exact two-sided (exploratory).
Outputs: summary.json, summary.md, chart-data CSVs in charts_data/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

EV = Path(__file__).resolve().parent
HELIX = Path.home() / "workspace/helix-eval"
R3BEV = HELIX / "logs/extension-round3b-2026-12-02"

Z95 = 1.959963984540054

COLLECT_STAGES = [
    # (arm_tag, runs_subdir, model_key, method_label)
    ("xfer-t0", "runs/collect3a", "xfer", "xfer temp 0.0"),
    ("xfer07-s1", "runs/collect3b-s1", "xfer", "xfer temp 0.7 s1"),
    ("xfer07-s2", "runs/collect3b-s2", "xfer", "xfer temp 0.7 s2"),
    ("clean07-s1", "runs/collect3c-s1", "clean", "clean temp 0.7 s1"),
    ("clean07-s2", "runs/collect3c-s2", "clean", "clean temp 0.7 s2"),
]
HARNESSES = ("pi-mono", "opencode", "hermes-agent")
COLL_HARNESSES = ("opencode", "hermes-agent")
EVAL_ARMS = ("base", "xfer", "xfer2")
REPEATS = ("r1", "r2")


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
    if not root.exists():
        return out
    for p in sorted(root.glob("*/result.json")):
        if ".attempt" in p.parent.name:
            continue
        rec = json.loads(p.read_text())
        out[rec["task_id"]] = rec
    return out


def arm_stats(recs: dict, task_ids: list):
    k = n = infra = text_only = 0
    for t in task_ids:
        r = recs.get(t)
        if r is None or r["classification"] == "INFRA":
            infra += 1
            continue
        n += 1
        if r["classification"] == "PASS":
            k += 1
        if r["harness"]["n_tool_calls"] == 0:
            text_only += 1
    return {"pass": k, "scored": n, "infra": infra, "text_only": text_only}


def with_ci(st):
    p, lo, hi = wilson(st["pass"], st["scored"])
    tp, tlo, thi = wilson(st["text_only"], st["scored"])
    return {**st, "pass_rate": p, "pass_ci95": [lo, hi],
            "text_only_rate": tp, "text_only_ci95": [tlo, thi]}


def paired_units(units_a, units_b):
    """units: list of (key, classification). Returns win counts + rows."""
    a_wins = b_wins = 0
    rows = []
    bmap = dict(units_b)
    for key, ca in units_a:
        cb = bmap[key]
        if ca == "INFRA" or cb == "INFRA":
            outcome = "infra_excluded"
        else:
            pa, pb = ca == "PASS", cb == "PASS"
            if pa and not pb:
                outcome = "a_win"; a_wins += 1
            elif pb and not pa:
                outcome = "b_win"; b_wins += 1
            elif pa and pb:
                outcome = "both_pass"
            else:
                outcome = "both_fail"
        rows.append({"key": key, "a": ca, "b": cb, "outcome": outcome})
    return {"a_only_wins": a_wins, "b_only_wins": b_wins,
            "mcnemar_p": mcnemar_exact(a_wins, b_wins), "rows": rows}


def main():
    summary = {"generated_from": "raw result.json trees (see RUN_REGISTRY.md)",
               "design": "DESIGN.md (extension-round3-prep) + ADDENDUM.md (extension-round3c), both pre-registered 2026-12-02"}

    held34 = (EV / "tasks_held34.txt").read_text().strip().split(",")
    lcb = (EV / "tasks_lcb.txt").read_text().strip().split(",")
    assert len(held34) == 30 and len(lcb) == 20

    # ---------- Collection round 3 ----------
    collect = {}
    collect_rows = []
    total_cells = 0
    for arm_tag, subdir, model_key, method in COLLECT_STAGES:
        for harness in COLL_HARNESSES:
            recs = load_runs(EV / subdir / harness / model_key)
            if not recs:
                continue
            st = arm_stats(recs, lcb)
            pass_tools = sum(1 for t in lcb
                             if recs.get(t, {}).get("classification") == "PASS"
                             and recs[t]["harness"]["n_tool_calls"] >= 1)
            total_cells += len(recs)
            collect.setdefault(harness, {})[arm_tag] = {
                **with_ci(st), "pass_with_tools": pass_tools, "method": method}
            for t in lcb:
                r = recs.get(t)
                if r is None:
                    continue
                collect_rows.append({
                    "harness": harness, "arm_tag": arm_tag, "method": method,
                    "task_id": t, "classification": r["classification"],
                    "n_tool_calls": r["harness"]["n_tool_calls"],
                    "steps": r["harness"]["steps"],
                })

    def read_jsonl(path):
        if not Path(path).exists():
            return []
        return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]

    new3_sft = read_jsonl(EV / "data-xfer-new3/sft_data.jsonl")
    new3_dpo = read_jsonl(EV / "data-xfer-new3/dpo_pairs.jsonl")
    sft3_by_harness, sft3_by_armtag = {}, {}
    for r in new3_sft:
        sft3_by_harness[r["harness_source"]] = sft3_by_harness.get(r["harness_source"], 0) + 1
        tag = r.get("arm_tag", "?")
        sft3_by_armtag[tag] = sft3_by_armtag.get(tag, 0) + 1
    dpo3_by_harness = {}
    for r in new3_dpo:
        dpo3_by_harness[r["harness_source"]] = dpo3_by_harness.get(r["harness_source"], 0) + 1
    round3b_multi_sft = 13  # round-1 4 + round-2 9 (round-3b RESULTS.md)
    cumulative_multi_sft = round3b_multi_sft + len(new3_sft)
    gate_threshold = 10
    gate_passed = len(new3_sft) >= gate_threshold
    summary["collection_round3"] = {
        "stages": collect,
        "total_cells": total_cells,
        "new3_sft": len(new3_sft),
        "new3_sft_by_harness": sft3_by_harness,
        "new3_sft_by_arm_tag": sft3_by_armtag,
        "new3_dpo": len(new3_dpo),
        "new3_dpo_by_harness": dpo3_by_harness,
        "round3b_multi_harness_sft": round3b_multi_sft,
        "cumulative_multi_harness_sft": cumulative_multi_sft,
        "yield_gate_threshold_new": gate_threshold,
        "yield_gate_passed": gate_passed,
        "verdict": ("gate PASSED -> training proceeded" if gate_passed else
                    "gate FAILED -> STOP before training (ADDENDUM §2)"),
    }

    # ---------- Training metrics (xfer2) ----------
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
            "adapter": "helix-lora-xfer2 (volume helix-adapters)",
            "data": "data-xfer2/ (round-3b data-xfer 37+7 + round-3 new; see data-xfer2/manifest.json)",
        }
    summary["training_xfer2"] = train_info

    # ---------- Eval: 30 held3+held4 x 3 harnesses x 3 arms x 2 repeats ----------
    eval_summary = {}
    eval_rows = []       # per (harness, repeat, task) with arm columns
    paired_rows = []     # per (harness, pair, repeat, task)
    pooled_pair_rows = []  # per (harness, pair, task) using pooled pass counts
    any_eval = any((EV / f"runs/eval-{r}").exists() for r in REPEATS)
    if any_eval:
        # recs[harness][repeat][arm] = {task_id: rec}
        recs = {}
        for harness in HARNESSES:
            recs[harness] = {}
            for rep in REPEATS:
                recs[harness][rep] = {
                    arm: load_runs(EV / f"runs/eval-{rep}" / harness / arm)
                    for arm in EVAL_ARMS}

        for harness in HARNESSES:
            hsum = {"repeats": {}, "pooled": {}, "paired": {}}
            for rep in REPEATS:
                hsum["repeats"][rep] = {
                    arm: with_ci(arm_stats(recs[harness][rep][arm], held34))
                    for arm in EVAL_ARMS}
            # pooled: combine both repeats (60 task-repeat units per arm)
            for arm in EVAL_ARMS:
                pooled = {"pass": 0, "scored": 0, "infra": 0, "text_only": 0}
                for rep in REPEATS:
                    st = arm_stats(recs[harness][rep][arm], held34)
                    for kk in pooled:
                        pooled[kk] += st[kk]
                hsum["pooled"][arm] = with_ci(pooled)
            # paired per repeat + pooled (unit = task x repeat)
            for pair_name, (a, b) in (("xfer2_vs_xfer", ("xfer2", "xfer")),
                                      ("xfer2_vs_base", ("xfer2", "base"))):
                per_rep = {}
                pooled_units_a, pooled_units_b = [], []
                for rep in REPEATS:
                    ua = [(t, recs[harness][rep][a][t]["classification"]) for t in held34]
                    ub = [(t, recs[harness][rep][b][t]["classification"]) for t in held34]
                    pr = paired_units(ua, ub)
                    per_rep[rep] = {"a_only_wins": pr["a_only_wins"],
                                    "b_only_wins": pr["b_only_wins"],
                                    "mcnemar_p": pr["mcnemar_p"]}
                    for row in pr["rows"]:
                        paired_rows.append({"harness": harness, "pair": pair_name,
                                            "repeat": rep, "task_id": row["key"],
                                            "outcome": row["outcome"]})
                    pooled_units_a += [(f"{rep}:{t}", c) for t, c in ua]
                    pooled_units_b += [(f"{rep}:{t}", c) for t, c in ub]
                prp = paired_units(pooled_units_a, pooled_units_b)
                hsum["paired"][pair_name] = {
                    "per_repeat": per_rep,
                    "pooled": {"a_only_wins": prp["a_only_wins"],
                               "b_only_wins": prp["b_only_wins"],
                               "mcnemar_p": prp["mcnemar_p"],
                               "note": "unit = task x repeat (60 pairs); repeats reuse the same 30 tasks (correlation caveat)"},
                }
                # per-task pooled outcome (pass counts across repeats)
                for t in held34:
                    ca = sum(1 for rep in REPEATS
                             if recs[harness][rep][a][t]["classification"] == "PASS")
                    cb = sum(1 for rep in REPEATS
                             if recs[harness][rep][b][t]["classification"] == "PASS")
                    if ca > cb:
                        outcome = "a_win"
                    elif cb > ca:
                        outcome = "b_win"
                    elif ca == 2:
                        outcome = "both_pass"
                    elif ca == 0:
                        outcome = "both_fail"
                    else:
                        outcome = "tie_partial"
                    pooled_pair_rows.append({
                        "harness": harness, "pair": pair_name, "task_id": t,
                        f"{a}_passes": ca, f"{b}_passes": cb, "outcome": outcome})
            eval_summary[harness] = hsum
            for rep in REPEATS:
                for t in held34:
                    row = {"harness": harness, "repeat": rep, "task_id": t}
                    for arm in EVAL_ARMS:
                        r = recs[harness][rep][arm][t]
                        row[arm] = r["classification"]
                        row[f"{arm}_tools"] = r["harness"]["n_tool_calls"]
                        row[f"{arm}_steps"] = r["harness"]["steps"]
                    eval_rows.append(row)

        # Criteria (ADDENDUM §4, pooled repeats)
        def pooled_st(h, a):
            return eval_summary[h]["pooled"][a]

        crit = {}
        for h in ("hermes-agent", "opencode"):
            crit[h] = {
                "pass_xfer2_ge_xfer": pooled_st(h, "xfer2")["pass"] >= pooled_st(h, "xfer")["pass"],
                "textonly_xfer2_le_xfer": pooled_st(h, "xfer2")["text_only"] <= pooled_st(h, "xfer")["text_only"],
            }
            crit[h]["met"] = all(crit[h].values())
        crit["pi-mono_no_regression"] = {
            "pass_xfer2_ge_xfer": pooled_st("pi-mono", "xfer2")["pass"] >= pooled_st("pi-mono", "xfer")["pass"],
            "textonly_xfer2": pooled_st("pi-mono", "xfer2")["text_only"],
            "textonly_xfer": pooled_st("pi-mono", "xfer")["text_only"],
        }
        crit["pi-mono_no_regression"]["met"] = crit["pi-mono_no_regression"]["pass_xfer2_ge_xfer"]
        crit["all_met"] = all(crit[h]["met"] for h in ("hermes-agent", "opencode", "pi-mono_no_regression"))
        eval_summary["criteria_ADDENDUM_S4"] = crit
    summary["eval_540"] = eval_summary if eval_summary else None

    (EV / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    # ---------- chart-data CSVs ----------
    cd = EV / "charts_data"
    cd.mkdir(exist_ok=True)
    with open(cd / "collect3_summary.csv", "w") as f:
        f.write("harness,arm_tag,method,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate,pass_with_tools\n")
        for h in COLL_HARNESSES:
            for arm_tag, s in collect.get(h, {}).items():
                f.write(f"{h},{arm_tag},{s['method']},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                        f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                        f"{s['text_only']},{s['text_only_rate']:.4f},{s['pass_with_tools']}\n")
    with open(cd / "collect3_per_task.csv", "w") as f:
        f.write("harness,arm_tag,method,task_id,classification,n_tool_calls,steps\n")
        for r in collect_rows:
            f.write(f"{r['harness']},{r['arm_tag']},{r['method']},{r['task_id']},"
                    f"{r['classification']},{r['n_tool_calls']},{r['steps']}\n")
    with open(cd / "yield_cumulative.csv", "w") as f:
        f.write("source,harness,arm_tag,sft_new,dpo_new\n")
        # round-3b baseline rows (from its manifest: 13 multi-harness SFT = 10 hermes + 3 opencode; 2 DPO hermes)
        f.write("round3b_cumulative,hermes-agent,rounds1-2,10,2\n")
        f.write("round3b_cumulative,opencode,rounds1-2,3,0\n")
        for h in COLL_HARNESSES:
            for arm_tag in sft3_by_armtag:
                n_sft = sum(1 for r in new3_sft
                            if r["harness_source"] == h and r.get("arm_tag") == arm_tag)
                n_dpo = sum(1 for r in new3_dpo
                            if r["harness_source"] == h
                            and (r.get("chosen_arm_tag") == arm_tag or r.get("rejected_arm_tag") == arm_tag))
                if n_sft or n_dpo:
                    f.write(f"round3_new,{h},{arm_tag},{n_sft},{n_dpo}\n")
    with open(cd / "training_loss_xfer2.csv", "w") as f:
        f.write("stage,step,epoch,loss,learning_rate,grad_norm\n")
        for r in train_rows:
            f.write(f"{r['stage']},{r['step']},{r['epoch']},{r['loss']},"
                    f"{r['learning_rate']},{r['grad_norm']}\n")
    if eval_rows:
        with open(cd / "eval_summary.csv", "w") as f:
            f.write("harness,repeat,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate,to_ci_lo,to_ci_hi\n")
            for h in HARNESSES:
                for rep in REPEATS:
                    for arm in EVAL_ARMS:
                        s = eval_summary[h]["repeats"][rep][arm]
                        f.write(f"{h},{rep},{arm},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                                f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                                f"{s['text_only']},{s['text_only_rate']:.4f},"
                                f"{s['text_only_ci95'][0]:.4f},{s['text_only_ci95'][1]:.4f}\n")
                for arm in EVAL_ARMS:
                    s = eval_summary[h]["pooled"][arm]
                    f.write(f"{h},pooled,{arm},{s['pass']},{s['scored']},{s['pass_rate']:.4f},"
                            f"{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                            f"{s['text_only']},{s['text_only_rate']:.4f},"
                            f"{s['text_only_ci95'][0]:.4f},{s['text_only_ci95'][1]:.4f}\n")
        with open(cd / "eval_per_task.csv", "w") as f:
            f.write("harness,repeat,task_id,base,xfer,xfer2,base_tools,xfer_tools,xfer2_tools,base_steps,xfer_steps,xfer2_steps\n")
            for r in eval_rows:
                f.write(f"{r['harness']},{r['repeat']},{r['task_id']},{r['base']},{r['xfer']},{r['xfer2']},"
                        f"{r['base_tools']},{r['xfer_tools']},{r['xfer2_tools']},"
                        f"{r['base_steps']},{r['xfer_steps']},{r['xfer2_steps']}\n")
        with open(cd / "eval_paired.csv", "w") as f:
            f.write("harness,pair,repeat,task_id,outcome\n")
            for r in paired_rows:
                f.write(f"{r['harness']},{r['pair']},{r['repeat']},{r['task_id']},{r['outcome']}\n")
        with open(cd / "eval_paired_pooled.csv", "w") as f:
            f.write("harness,pair,task_id,a_passes,b_passes,outcome\n")
            for r in pooled_pair_rows:
                a, b = r["pair"].split("_vs_")
                f.write(f"{r['harness']},{r['pair']},{r['task_id']},"
                        f"{r[f'{a}_passes']},{r[f'{b}_passes']},{r['outcome']}\n")

    # ---------- summary.md ----------
    def fmt(s):
        return (f"{s['pass']}/{s['scored']} ({100*s['pass_rate']:.1f}%, "
                f"95% CI {100*s['pass_ci95'][0]:.1f}-{100*s['pass_ci95'][1]:.1f})")

    lines = ["# HELIX extension round-3c (fix round) — summary (recomputed from raw outputs)", ""]
    lines.append("## Collection round 3 (20 lcb train tasks)")
    for h in COLL_HARNESSES:
        for arm_tag, s in collect.get(h, {}).items():
            lines.append(f"- **{h}/{s['method']}**: {fmt(s)}, text-only "
                         f"{s['text_only']}/{s['scored']}, PASS+tools {s['pass_with_tools']}.")
    lines.append(f"- Round-3 extraction (shim-verified, deduped vs round-3b data-xfer): "
                 f"{len(new3_sft)} NEW SFT ({sft3_by_harness}; by arm {sft3_by_armtag}), "
                 f"{len(new3_dpo)} NEW DPO ({dpo3_by_harness}).")
    lines.append(f"- **Yield gate (ADDENDUM §2, >= {gate_threshold} NEW SFT): {len(new3_sft)} "
                 f"(cumulative {cumulative_multi_sft} vs round-3b's {round3b_multi_sft}) -> "
                 f"{'PASSED' if gate_passed else 'FAILED'} — {summary['collection_round3']['verdict']}**")
    lines.append("")
    lines.append("## Training (helix-lora-xfer2)")
    if train_info:
        lines.append(f"- Run {train_info['run_id']}: SFT {train_info['sft_steps']} steps, "
                     f"loss {train_info['sft_loss_first']} -> {train_info['sft_loss_last']}; "
                     f"DPO {train_info['dpo_steps']} steps, "
                     f"loss {train_info['dpo_loss_first']} -> {train_info['dpo_loss_last']}. "
                     f"Per-step metrics in charts_data/training_loss_xfer2.csv.")
    else:
        lines.append("- Not trained (gate failed).")
    lines.append("")
    if eval_summary:
        lines.append("## Eval (30 held3+held4, 3 harnesses x 3 arms x 2 repeats, fresh runs)")
        for h in HARNESSES:
            e = eval_summary[h]
            for arm in EVAL_ARMS:
                s = e["pooled"][arm]
                r1 = e["repeats"]["r1"][arm]
                r2 = e["repeats"]["r2"][arm]
                lines.append(f"- **{h}/{arm} pooled**: {fmt(s)}, text-only "
                             f"{s['text_only']}/{s['scored']} "
                             f"(r1 {r1['pass']}/{r1['scored']} to={r1['text_only']}; "
                             f"r2 {r2['pass']}/{r2['scored']} to={r2['text_only']}).")
            for pair_name in ("xfer2_vs_xfer", "xfer2_vs_base"):
                pr = e["paired"][pair_name]
                lines.append(f"  - McNemar {pair_name}: pooled p={pr['pooled']['mcnemar_p']:.4f} "
                             f"(a-only {pr['pooled']['a_only_wins']}, b-only {pr['pooled']['b_only_wins']}); "
                             f"r1 p={pr['per_repeat']['r1']['mcnemar_p']:.4f}, "
                             f"r2 p={pr['per_repeat']['r2']['mcnemar_p']:.4f}.")
        crit = eval_summary["criteria_ADDENDUM_S4"]
        lines.append(f"- **Criteria (ADDENDUM §4): hermes-agent {'MET' if crit['hermes-agent']['met'] else 'NOT MET'}; "
                     f"opencode {'MET' if crit['opencode']['met'] else 'NOT MET'}; "
                     f"pi-mono no-regression {'MET' if crit['pi-mono_no_regression']['met'] else 'NOT MET'}** "
                     f"(details in summary.json).")
    (EV / "summary.md").write_text("\n".join(lines) + "\n")

    print(json.dumps({
        "collect3": {h: {tag: f"{s['pass']}/{s['scored']} (PASS+tools {s['pass_with_tools']}, to={s['text_only']})"
                         for tag, s in collect.get(h, {}).items()}
                     for h in COLL_HARNESSES},
        "new3_sft": len(new3_sft), "new3_dpo": len(new3_dpo),
        "cumulative_multi_sft": cumulative_multi_sft, "gate_passed": gate_passed,
        "training": train_info,
        "eval_pooled": ({h: {a: f"{eval_summary[h]['pooled'][a]['pass']}/{eval_summary[h]['pooled'][a]['scored']} "
                                 f"to={eval_summary[h]['pooled'][a]['text_only']}"
                             for a in EVAL_ARMS} for h in HARNESSES}
                        if eval_summary else None),
        "criteria": (eval_summary["criteria_ADDENDUM_S4"] if eval_summary else None),
    }, indent=2))


if __name__ == "__main__":
    main()
