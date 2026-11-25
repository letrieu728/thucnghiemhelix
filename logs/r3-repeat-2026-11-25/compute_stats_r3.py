#!/usr/bin/env python3
"""R3 three-run analysis (2026-11-25): compare the O2 run, the O1 repeat and
the R3 repeat, cell by cell, per the pre-registered analysis in R3/DESIGN.md
section 3.

  - Per-cell agreement (same PASS/FAIL in all 3 runs) per arm and per cohort
    (held3 / held4 only — R3 scope is the 30 primary tasks).
  - Pooled 3-run Pass@1 per arm x cohort (k/45 per 15-task cohort, k/90 for
    the 30-task primary) + Wilson 95% CI. This is a DESCRIPTIVE 3-run rate,
    never a new independent estimate.
  - Primary comparison (clean vs base, 30 unseen tasks): McNemar computed
    SEPARATELY for the O2 run, the O1 run and the R3 run. NEVER pool
    p-values across runs (runs are replicates, not new independent samples).
  - Pooled 90-pair McNemar computed EXPLORATORY ONLY, labelled "90 replicate
    pairs, not 90 independent tasks" — never used as the main evidence for
    claiming p < 0.05.
  - Base-drift check: base O2 vs O1 vs R3 on the same 30 tasks.
  - Re-read of the O2 verdict under 3 runs (written to RESULTS.md of R3).

SCOPE: base + clean only, 30 primary tasks (held3+held4) x 3 runs = 180
cells. Held2 is NOT in R3 scope (R3 did not run held2); realtool is not
repeated (its numbers stay at earlier runs).

Reads O2 runs read-only from ../o2-clean-retrain/runs/, O1 runs read-only
from ../o1-repeats/runs-repeat/, R3 runs from runs-r3/ in this directory.
Writes r3_3run_summary.json + r3_3run_summary.md.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent
IMPROV_DIR = LOG_DIR.parent / "improvement-6usd-2026-11-20"
O2_DIR = IMPROV_DIR / "o2-clean-retrain"
O1_DIR = IMPROV_DIR / "o1-repeats"

COHORTS = ("held3", "held4")  # R3 scope: primary 30 tasks only
MODELS = ("base", "clean")
RUNS = ("o2", "o1", "r3")


def wilson(k: int, n: int, z: float = 1.959964):
    """Wilson 95% score interval (copied verbatim from O2 compute_stats.py)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(gains: int, losses: int) -> float:
    """Two-sided exact McNemar p-value (copied verbatim from O2 compute_stats.py)."""
    n = gains + losses
    if n == 0:
        return 1.0
    m = min(gains, losses)
    tail = sum(math.comb(n, i) for i in range(m + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def load_run(run_dir: Path):
    out = {}
    for p in sorted((run_dir / "pi-mono").glob("*/*/result.json")):
        if ".attempt" in p.parent.name:
            continue
        rec = json.loads(p.read_text(encoding="utf-8"))
        out[(rec["model_key"], rec["task_id"])] = rec
    return out


def paired_mcnemar(results, model_a, model_b, task_ids):
    """Paired McNemar, excluding pairs where either side is INFRA (same
    rule as O2 compute_stats.paired()). An INFRA pair is NEVER counted as
    a win or a loss for either side; it is listed in excluded_pairs."""
    pairs, excluded = [], []
    for t in task_ids:
        a = results.get((model_a, t))
        b = results.get((model_b, t))
        assert a is not None and b is not None, f"missing run {model_a}/{model_b} {t}"
        if a["classification"] == "INFRA" or b["classification"] == "INFRA":
            excluded.append({"task_id": t, "reason": "infra_on_at_least_one_side",
                             model_a: a["classification"],
                             model_b: b["classification"]})
            continue
        pairs.append((t, a["classification"] == "PASS", b["classification"] == "PASS"))
    gains = sum(1 for _t, a, b in pairs if not a and b)
    losses = sum(1 for _t, a, b in pairs if a and not b)
    return {
        "model_a": model_a, "model_b": model_b,
        "paired_tasks": len(pairs),
        "excluded_pairs": excluded,
        "gains_fail_to_pass": gains, "losses_pass_to_fail": losses,
        "same_pass": sum(1 for _t, a, b in pairs if a and b),
        "same_fail": sum(1 for _t, a, b in pairs if not a and not b),
        "exact_p_two_sided": round(mcnemar_exact(gains, losses), 4),
        "flips": [{"task_id": t, f"{model_a}_pass": a, f"{model_b}_pass": b}
                  for (t, a, b) in pairs if a != b],
    }


def main():
    task_order = [p["id"] for p in
                  json.loads((LOG_DIR / "tasks.json").read_text(encoding="utf-8"))
                  if p["id"].startswith(("held3_", "held4_"))]
    assert len(task_order) == 30, f"R3 primary tasks must be 30, got {len(task_order)}"
    by_cohort = {c: [t for t in task_order if t.startswith(c + "_")] for c in COHORTS}
    for c in COHORTS:
        assert len(by_cohort[c]) == 15

    runs = {
        "o2": load_run(O2_DIR / "runs"),
        "o1": load_run(O1_DIR / "runs-repeat"),
        "r3": load_run(LOG_DIR / "runs-r3"),
    }
    for model in MODELS:
        for t in task_order:
            for r in RUNS:
                assert (model, t) in runs[r], f"{r} missing {model} {t}"

    def is_pass(rec):
        return rec["classification"] == "PASS"

    def no_tool(rec):
        return rec["harness"]["n_tool_calls"] == 0

    summary = {
        "experiment": "R3-repeat (2026-11-25): 3-run analysis of the primary clean-vs-base comparison",
        "design": "R3/DESIGN.md section 3 (pre-registered)",
        "scope": ("base + clean only, 30 primary tasks (held3+held4) x 3 runs = "
                  "180 cells. Held2 not in R3 scope; realtool not repeated."),
        "runs": {"o2": "O2 run (1st, 2026-11-20)", "o1": "O1 repeat (2nd, 2026-11-20)",
                 "r3": "R3 repeat (3rd, 2026-11-25)"},
        "agreement": {},
        "pooled_3run": {},
        "mcnemar_per_run": {},
        "mcnemar_pooled_exploratory": {},
        "base_drift": {},
        "verdict_reread": {},
    }

    def scored(model, t):
        """True if all 3 runs scored (PASS/FAIL) this cell for this model.
        INFRA cells are excluded from agreement/pooled counts, never
        counted as FAIL."""
        return all(runs[r][(model, t)]["classification"] in ("PASS", "FAIL") for r in RUNS)

    # --- Per-cell agreement (same PASS/FAIL in all 3 runs) per arm/cohort.
    # Cells with an INFRA in any run are excluded (listed, not counted).
    for model in MODELS:
        sc = [t for t in task_order if scored(model, t)]
        agree = sum(1 for t in sc
                    if is_pass(runs["o2"][(model, t)]) == is_pass(runs["o1"][(model, t)]) == is_pass(runs["r3"][(model, t)]))
        flips = [{"task_id": t, "o2": runs["o2"][(model, t)]["classification"],
                  "o1": runs["o1"][(model, t)]["classification"],
                  "r3": runs["r3"][(model, t)]["classification"]}
                 for t in sc
                 if len({is_pass(runs[r][(model, t)]) for r in RUNS}) > 1]
        overall = {"n_cells": len(task_order), "n_cells_scored_all_3_runs": len(sc),
                   "n_agree": agree,
                   "agreement_rate": round(agree / len(sc), 4) if sc else 0.0,
                   "n_flips": len(flips), "flips": flips,
                   "excluded_infra_cells": [t for t in task_order if t not in sc]}
        cohorts = {}
        for cohort in COHORTS:
            tasks = by_cohort[cohort]
            sct = [t for t in tasks if scored(model, t)]
            a = sum(1 for t in sct
                    if is_pass(runs["o2"][(model, t)]) == is_pass(runs["o1"][(model, t)]) == is_pass(runs["r3"][(model, t)]))
            fl = [{"task_id": t, "o2": runs["o2"][(model, t)]["classification"],
                   "o1": runs["o1"][(model, t)]["classification"],
                   "r3": runs["r3"][(model, t)]["classification"]}
                  for t in sct
                  if len({is_pass(runs[r][(model, t)]) for r in RUNS}) > 1]
            cohorts[cohort] = {"n_cells": len(tasks), "n_cells_scored_all_3_runs": len(sct),
                               "n_agree": a,
                               "agreement_rate": round(a / len(sct), 4) if sct else 0.0,
                               "n_flips": len(fl), "flips": fl,
                               "excluded_infra_cells": [t for t in tasks if t not in sct]}
        summary["agreement"][model] = {"overall": overall, "cohorts": cohorts}

    # --- Pooled 3-run Pass@1 per arm x cohort + primary (descriptive).
    # Denominators count SCORED cells only (INFRA cells excluded, not 0).
    for model in MODELS:
        entry = {"cohorts": {}, "primary_held3_held4": {}}
        for cohort in COHORTS:
            tasks = by_cohort[cohort]
            sct = [(r, t) for r in RUNS for t in tasks
                   if runs[r][(model, t)]["classification"] in ("PASS", "FAIL")]
            k = sum(is_pass(runs[r][(model, t)]) for (r, t) in sct)
            n = len(sct)
            lo, hi = wilson(k, n)
            entry["cohorts"][cohort] = {
                "k": k, "n": n, "rate": round(k / n, 4) if n else 0.0,
                "wilson95": [round(lo, 4), round(hi, 4)],
                "o2_pass": sum(is_pass(runs["o2"][(model, t)]) for t in tasks),
                "o1_pass": sum(is_pass(runs["o1"][(model, t)]) for t in tasks),
                "r3_pass": sum(is_pass(runs["r3"][(model, t)]) for t in tasks),
            }
        sct = [(r, t) for r in RUNS for t in task_order
               if runs[r][(model, t)]["classification"] in ("PASS", "FAIL")]
        k = sum(is_pass(runs[r][(model, t)]) for (r, t) in sct)
        n = len(sct)
        lo, hi = wilson(k, n)
        entry["primary_held3_held4"] = {
            "k": k, "n": n, "rate": round(k / n, 4) if n else 0.0,
            "wilson95": [round(lo, 4), round(hi, 4)],
            "o2_pass": sum(is_pass(runs["o2"][(model, t)]) for t in task_order),
            "o1_pass": sum(is_pass(runs["o1"][(model, t)]) for t in task_order),
            "r3_pass": sum(is_pass(runs["r3"][(model, t)]) for t in task_order),
        }
        summary["pooled_3run"][model] = entry

    # --- Text-only per run (for the C1 re-read).
    text_only = {}
    for model in MODELS:
        text_only[model] = {}
        for run_name in RUNS:
            run = runs[run_name]
            text_only[model][run_name] = {
                "primary_30": sum(no_tool(run[(model, t)]) for t in task_order),
                "cohorts": {c: sum(no_tool(run[(model, t)]) for t in by_cohort[c])
                            for c in COHORTS},
            }
    summary["text_only_per_run"] = text_only

    # --- McNemar clean vs base, primary 30, SEPARATELY per run.
    for run_name in RUNS:
        summary["mcnemar_per_run"][run_name] = {
            "primary_30": paired_mcnemar(runs[run_name], "base", "clean", task_order),
        }

    # --- Pooled 90-pair McNemar, EXPLORATORY ONLY.
    gains = sum(summary["mcnemar_per_run"][r]["primary_30"]["gains_fail_to_pass"] for r in RUNS)
    losses = sum(summary["mcnemar_per_run"][r]["primary_30"]["losses_pass_to_fail"] for r in RUNS)
    n_paired_total = sum(summary["mcnemar_per_run"][r]["primary_30"]["paired_tasks"] for r in RUNS)
    summary["mcnemar_pooled_exploratory"] = {
        "label": ("EXPLORATORY ONLY — replicate pairs (30+30+29 paired tasks; "
                  "one pair excluded for INFRA), NOT independent tasks. "
                  "Never used as main evidence for p < 0.05."),
        "paired_pairs": n_paired_total,
        "gains_fail_to_pass": gains, "losses_pass_to_fail": losses,
        "same_pass": sum(summary["mcnemar_per_run"][r]["primary_30"]["same_pass"] for r in RUNS),
        "same_fail": sum(summary["mcnemar_per_run"][r]["primary_30"]["same_fail"] for r in RUNS),
        "exact_p_two_sided": round(mcnemar_exact(gains, losses), 4),
    }

    # --- Base drift across 3 runs, same 30 tasks.
    drift_flips = [{"task_id": t, "o2": runs["o2"][("base", t)]["classification"],
                    "o1": runs["o1"][("base", t)]["classification"],
                    "r3": runs["r3"][("base", t)]["classification"]}
                   for t in task_order
                   if len({is_pass(runs[r][("base", t)]) for r in RUNS}) > 1]
    summary["base_drift"] = {
        "n_tasks_compared": 30,
        "n_cells_differing_across_3_runs": len(drift_flips),
        "o2_pass_30": sum(is_pass(runs["o2"][("base", t)]) for t in task_order),
        "o1_pass_30": sum(is_pass(runs["o1"][("base", t)]) for t in task_order),
        "r3_pass_30": sum(is_pass(runs["r3"][("base", t)]) for t in task_order),
        "flips": drift_flips,
    }

    # --- Re-read of the O2 verdict (C1/C2) in each run (DESIGN §3 rules).
    # Denominators are SCORED cells; an INFRA cell is reported, not counted
    # as PASS or FAIL.
    def verdict_for(run):
        c1 = sum(no_tool(run[("clean", t)]) for t in task_order)
        n_scored_clean = sum(run[("clean", t)]["classification"] in ("PASS", "FAIL")
                             for t in task_order)
        n_scored_base = sum(run[("base", t)]["classification"] in ("PASS", "FAIL")
                            for t in task_order)
        c2_clean = sum(is_pass(run[("clean", t)]) for t in task_order)
        c2_base = sum(is_pass(run[("base", t)]) for t in task_order)
        return {
            "c1_text_only_clean": c1, "c1_text_only_clean_30": c1, "c1_met": c1 <= 1,
            "c2_clean_pass": c2_clean, "c2_clean_pass_30": c2_clean,
            "c2_clean_n_scored": n_scored_clean,
            "c2_base_pass": c2_base, "c2_base_pass_30": c2_base,
            "c2_base_n_scored": n_scored_base,
            "c2_diff": c2_clean - c2_base, "c2_met": (c2_clean - c2_base) >= 0,
            "clean_beats_base_by_ge_4": (c2_clean - c2_base) >= 4,
        }
    v = {r: verdict_for(runs[r]) for r in RUNS}
    all_hold = all(v[r]["c1_met"] and v[r]["c2_met"] for r in RUNS)
    summary["verdict_reread"] = {
        "o2_run": v["o2"], "o1_run": v["o1"], "r3_run": v["r3"],
        "c1_c2_hold_in_all_3_runs": all_hold,
        "reread": ("phán quyết O2 ổn định qua 3 lượt" if all_hold else
                   "phán quyết O2 KHÔNG ổn định — báo cáo cả 3 lượt, không chọn lượt đẹp"),
        "reversal_in_run3": (not v["r3"]["c1_met"]) or (not v["r3"]["c2_met"]),
    }

    (LOG_DIR / "r3_3run_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    L = []
    L.append("# R3 — Phân tích 3 lượt (O2 + O1 + R3, pi-mono, 30 bài chính)")
    L.append("")
    L.append("Phạm vi: base + clean (30 ô × 3 lượt). Held2 không nằm trong phạm vi "
             "R3; nhánh realtool không lặp lại.")
    L.append("")
    L.append("Tỉ lệ gộp 3 lượt là **tỉ lệ mô tả trên 3 lượt**, không phải một ước "
             "lượng độc lập mới. McNemar tính RIÊNG từng lượt, không gộp p-value "
             "qua các lượt. McNemar gộp 90 cặp chỉ dạng KHÁM PHÁ (90 cặp replicate, "
             "không phải 90 bài độc lập).")
    L.append("")
    L.append("## 1. Tỉ lệ ô đồng thuận (cùng PASS/FAIL ở cả 3 lượt)")
    L.append("")
    L.append("| model | tổng thể (ô đã chấm cả 3 lượt) | held3 | held4 |")
    L.append("|---|---|---|---|")
    for model in MODELS:
        a = summary["agreement"][model]
        def cell(e):
            return f"{e['n_agree']}/{e['n_cells_scored_all_3_runs']} ({e['agreement_rate']:.2f})"
        L.append(f"| {model} | {cell(a['overall'])} | {cell(a['cohorts']['held3'])} | {cell(a['cohorts']['held4'])} |")
    L.append("")
    for model in MODELS:
        flips = summary["agreement"][model]["overall"]["flips"]
        if flips:
            L.append(f"Ô đổi kết quả giữa các lượt — {model} ({len(flips)} ô): " +
                     ", ".join(f"{f['task_id']} ({f['o2']}→{f['o1']}→{f['r3']})" for f in flips))
    L.append("")
    L.append("## 2. Pass@1 gộp 3 lượt (mô tả) + Wilson 95% CI")
    L.append("")
    L.append("| model | held3 (k/n ô đã chấm) | held4 (k/n ô đã chấm) | chính 30 bài (k/n ô đã chấm) |")
    L.append("|---|---|---|---|")
    for model in MODELS:
        p = summary["pooled_3run"][model]
        def cell(e):
            return f"{e['k']}/{e['n']} [{e['wilson95'][0]:.4f}, {e['wilson95'][1]:.4f}]"
        L.append(f"| {model} | {cell(p['cohorts']['held3'])} | {cell(p['cohorts']['held4'])} | {cell(p['primary_held3_held4'])} |")
    L.append("")
    for model in MODELS:
        p = summary["pooled_3run"][model]["primary_held3_held4"]
        r3_n = summary["verdict_reread"]["r3_run"]["c2_clean_n_scored" if model == "clean" else "c2_base_n_scored"]
        L.append(f"- {model} chính 30 bài: lượt O2 {p['o2_pass']}/30, lượt O1 {p['o1_pass']}/30, "
                 f"lượt R3 {p['r3_pass']}/{r3_n} (ô INFRA không tính) → gộp {p['k']}/{p['n']} ô đã chấm.")
    L.append("")
    L.append("## 3. So sánh chính clean vs base, 30 bài chưa thấy — McNemar RIÊNG từng lượt")
    L.append("")
    L.append("| lượt | clean | base | chênh | gains | losses | same_pass | same_fail | p (exact, 2 phía) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for run_name in RUNS:
        m = summary["mcnemar_per_run"][run_name]["primary_30"]
        vv = summary["verdict_reread"][f"{run_name}_run"]
        L.append(f"| {run_name.upper()} | {vv['c2_clean_pass_30']}/30 | "
                 f"{vv['c2_base_pass_30']}/30 | {vv['c2_diff']:+d} | "
                 f"{m['gains_fail_to_pass']} | {m['losses_pass_to_fail']} | "
                 f"{m['same_pass']} | {m['same_fail']} | {m['exact_p_two_sided']} |")
    L.append("")
    for run_name in RUNS:
        ex = summary["mcnemar_per_run"][run_name]["primary_30"]["excluded_pairs"]
        if ex:
            L.append(f"Lượt {run_name.upper()}: {len(ex)} cặp bị loại khỏi McNemar vì INFRA: " +
                     ", ".join(f"{e['task_id']} (base {e['base']}, clean {e['clean']})" for e in ex) +
                     " — cặp này KHÔNG tính là thắng/thua cho bên nào.")
    pe = summary["mcnemar_pooled_exploratory"]
    L.append(f"McNemar gộp KHÁM PHÁ ({pe['paired_pairs']} cặp replicate): gains {pe['gains_fail_to_pass']}, "
             f"losses {pe['losses_pass_to_fail']}, p = {pe['exact_p_two_sided']} — "
             f"{pe['label']}")
    L.append("")
    L.append("Text-only (C1) từng lượt, 30 bài chính: " +
             ", ".join(f"clean lượt {r.upper()} {summary['text_only_per_run']['clean'][r]['primary_30']}/30"
                       for r in RUNS) + " (ngưỡng ≤ 1/30); " +
             ", ".join(f"base lượt {r.upper()} {summary['text_only_per_run']['base'][r]['primary_30']}/30"
                       for r in RUNS) + ".")
    L.append("")
    L.append("## 4. Kiểm tra base drift qua 3 lượt (base, cùng 30 bài)")
    L.append("")
    d = summary["base_drift"]
    L.append(f"- Base: lượt O2 {d['o2_pass_30']}/30; lượt O1 {d['o1_pass_30']}/30; "
             f"lượt R3 {d['r3_pass_30']}/30; số ô đổi kết quả giữa các lượt: "
             f"**{d['n_cells_differing_across_3_runs']}/30**.")
    if d["flips"]:
        L.append("- Ô base đổi kết quả: " +
                 ", ".join(f"{f['task_id']} ({f['o2']}→{f['o1']}→{f['r3']})" for f in d["flips"]))
    L.append("")
    L.append("## 5. Đọc lại phán quyết O2 dưới ánh sáng 3 lượt")
    L.append("")
    vv = summary["verdict_reread"]
    for run_name in RUNS:
        x = vv[f"{run_name}_run"]
        L.append(f"- Lượt {run_name.upper()}: C1 {'ĐẠT' if x['c1_met'] else 'KHÔNG ĐẠT'} "
                 f"(text-only {x['c1_text_only_clean_30']}/30 ô), C2 "
                 f"{'ĐẠT' if x['c2_met'] else 'KHÔNG ĐẠT'} "
                 f"(clean {x['c2_clean_pass_30']}/{x['c2_clean_n_scored']} ô đã chấm vs base "
                 f"{x['c2_base_pass_30']}/{x['c2_base_n_scored']} ô đã chấm, "
                 f"chênh {x['c2_diff']:+d}).")
    L.append(f"- **{vv['reread']}**")
    L.append("")
    (LOG_DIR / "r3_3run_summary.md").write_text("\n".join(L), encoding="utf-8")

    print("agreement:", json.dumps(summary["agreement"], ensure_ascii=False))
    print("pooled:", json.dumps(summary["pooled_3run"], ensure_ascii=False))
    print("mcnemar per run:", json.dumps(summary["mcnemar_per_run"], ensure_ascii=False))
    print("mcnemar pooled (exploratory):", json.dumps(summary["mcnemar_pooled_exploratory"], ensure_ascii=False))
    print("drift:", json.dumps(summary["base_drift"], ensure_ascii=False))
    print("verdict:", summary["verdict_reread"]["reread"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
