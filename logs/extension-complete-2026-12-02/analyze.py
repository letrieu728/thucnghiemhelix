#!/usr/bin/env python3
"""Independent analysis for HELIX extension completion (2026-12-02).

Recomputes everything from raw result.json files (never from summary files):
  - Phase 1: opencode + hermes-agent, base vs clean, 30 held3+held4 tasks.
  - Phase 2: v6 fixtures (group-regenerated, public-test graded), pi-mono,
    base vs clean, 16 fixtures. Participation + text-only primary; Pass@1
    descriptive. Also re-grades every v6 solution_final.py against the
    PRISTINE fixture test file (same rule as the driver) as an independent
    verification of the recorded classification.
  - Phase 2b: held2 15 tasks, pi-mono, base vs clean (descriptive;
    adaptation caveat — held2 shaped the fix design).
  - Historical pi-mono pooled (O2 + O1 + R3, 3 runs x 30 tasks): recomputed
    from the three raw run trees and cross-checked against
    r3_3run_summary.json. Kept in the old reporting form (k/89, k/90);
    repeats share tasks, so pooled counts are NOT independent samples and
    no p<0.05 claim is made from them (DESIGN §6).

Statistics: Wilson 95% CI for rates; McNemar exact two-sided (exploratory)
for paired clean-vs-base comparisons. Verdicts follow DESIGN.md §3-§5
(pre-registered 2026-12-02, before any GPU run).

Outputs: summary.json, summary.md, and chart-data CSVs in charts_data/.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

EV = Path(__file__).resolve().parent
HELIX = Path.home() / "workspace/helix-eval"
THUC = HELIX / "logs/improvement-6usd-2026-11-20"
R3 = HELIX / "logs/r3-repeat-2026-11-25"
FIXTURES_ROOT = HELIX / "fork/packages/conformance/fixtures/tasks"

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
    """PASS/FAIL/INFRA counts + text-only among scored, for the given tasks."""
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
    """Paired per-task outcomes; McNemar on PASS/FAIL (INFRA cells excluded)."""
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


def grade_pristine(fixture_id: str, solution_path: Path):
    """Re-grade exactly like the v6 driver: pristine test file, exit 0 + marker."""
    test_path = FIXTURES_ROOT / fixture_id / "workspace" / "test_solution.py"
    marker = f"{fixture_id} tests passed"
    with tempfile.TemporaryDirectory(prefix="helix-v6-regrade-") as td:
        tmp = Path(td)
        (tmp / "solution.py").write_bytes(solution_path.read_bytes())
        (tmp / "test_solution.py").write_bytes(test_path.read_bytes())
        try:
            proc = subprocess.run([sys.executable, "test_solution.py"], cwd=td,
                                  capture_output=True, text=True, timeout=60)
            return proc.returncode == 0 and marker in proc.stdout
        except subprocess.TimeoutExpired:
            return False


def main():
    summary = {"generated_from": "raw result.json trees (see RUN_REGISTRY.md)",
               "design": "DESIGN.md pre-registered 2026-12-02"}

    # ---------- task lists ----------
    held34 = (R3 / "tasks_r3.txt").read_text().strip().split(",")
    held2 = [t["id"] for t in json.loads((R3 / "tasks.json").read_text())
             if t["id"].startswith("held2_")]
    v6_ids = [f["id"] for f in json.loads((EV / "fixtures.json").read_text())]
    assert len(held34) == 30 and len(held2) == 15 and len(v6_ids) == 16

    # ---------- Phase 1 ----------
    phase1 = {}
    for harness in ("opencode", "hermes-agent"):
        base = load_runs(EV / "runs/phase1" / harness / "base")
        clean = load_runs(EV / "runs/phase1" / harness / "clean")
        bs, cs = arm_stats(base, held34), arm_stats(clean, held34)
        pr = paired(base, clean, held34)
        bp, blo, bhi = wilson(bs["pass"], bs["scored"])
        cp, clo, chi = wilson(cs["pass"], cs["scored"])
        bt, btlo, bthi = wilson(bs["text_only"], bs["scored"])
        ct, ctlo, cthi = wilson(cs["text_only"], cs["scored"])
        phase1[harness] = {
            "base": {**bs, "pass_rate": bp, "pass_ci95": [blo, bhi],
                     "text_only_rate": bt, "text_only_ci95": [btlo, bthi]},
            "clean": {**cs, "pass_rate": cp, "pass_ci95": [clo, chi],
                      "text_only_rate": ct, "text_only_ci95": [ctlo, cthi]},
            "paired": pr,
        }
    # verdicts per DESIGN §3
    h1a = {h: phase1[h]["clean"]["text_only"] <= phase1[h]["base"]["text_only"]
           for h in phase1}
    h1b = {h: phase1[h]["clean"]["pass"] >= phase1[h]["base"]["pass"]
           for h in phase1}
    if all(h1a.values()) and all(h1b.values()):
        verdict1 = "transfer confirmed (H1a and H1b hold on both harnesses)"
    elif not all(h1a.values()):
        bad = [h for h, ok in h1a.items() if not ok]
        verdict1 = (f"behaviour does not transfer cleanly to: {', '.join(bad)} "
                    "(clean text-only > base text-only there)")
    else:
        verdict1 = "MIXED (H1a holds but clean loses >=2 tasks on >=1 harness)"
    phase1["H1a_textonly_clean_le_base"] = h1a
    phase1["H1b_pass_clean_ge_base"] = h1b
    phase1["verdict"] = verdict1
    summary["phase1"] = phase1

    # ---------- Phase 2 (v6) ----------
    v6 = {}
    regrade_mismatch = []
    per_fixture = []
    for arm in ("base", "clean"):
        recs = load_runs(EV / "runs/phase2/pi-mono" / arm)
        st = arm_stats(recs, v6_ids)
        part = sum(1 for t in v6_ids
                   if (recs[t]["mechanism"]["read_solution"]
                       or recs[t]["mechanism"]["edited_solution"]
                       or recs[t]["mechanism"]["ran_test_command"]))
        anytool = sum(1 for t in v6_ids if recs[t]["harness"]["n_tool_calls"] > 0)
        pp, plo, phi = wilson(part, len(v6_ids))
        tp, tlo, thi = wilson(st["text_only"], len(v6_ids))
        kp, klo, khi = wilson(st["pass"], len(v6_ids))
        v6[arm] = {**st, "participation": part, "any_tool": anytool,
                   "participation_rate": pp, "participation_ci95": [plo, phi],
                   "text_only_rate": tp, "text_only_ci95": [tlo, thi],
                   "pass_rate": kp, "pass_ci95": [klo, khi]}
        # independent re-grade of every solution against the pristine test file
        for t in v6_ids:
            sol = EV / "runs/phase2/pi-mono" / arm / t / "solution_final.py"
            regraded = grade_pristine(t, sol)
            recorded = recs[t]["classification"] == "PASS"
            if regraded != recorded:
                regrade_mismatch.append(f"{arm}/{t}: recorded={recorded} regraded={regraded}")
    brecs = load_runs(EV / "runs/phase2/pi-mono/base")
    crecs = load_runs(EV / "runs/phase2/pi-mono/clean")
    b_part = c_part = 0  # discordant participation pairs
    for t in v6_ids:
        rb, rc = brecs[t], crecs[t]
        pb = (rb["mechanism"]["read_solution"] or rb["mechanism"]["edited_solution"]
              or rb["mechanism"]["ran_test_command"])
        pc = (rc["mechanism"]["read_solution"] or rc["mechanism"]["edited_solution"]
              or rc["mechanism"]["ran_test_command"])
        if pc and not pb:
            b_part += 1
        elif pb and not pc:
            c_part += 1
        per_fixture.append({
            "fixture_id": t,
            "base_class": rb["classification"], "clean_class": rc["classification"],
            "base_participation": bool(pb), "clean_participation": bool(pc),
            "base_tools": rb["harness"]["n_tool_calls"],
            "clean_tools": rc["harness"]["n_tool_calls"],
            "base_read": rb["mechanism"]["read_solution"],
            "clean_read": rc["mechanism"]["read_solution"],
            "base_edit": rb["mechanism"]["edited_solution"],
            "clean_edit": rc["mechanism"]["edited_solution"],
            "base_ran_test": rb["mechanism"]["ran_test_command"],
            "clean_ran_test": rc["mechanism"]["ran_test_command"],
        })
    diff = v6["clean"]["participation"] - v6["base"]["participation"]
    v6["participation_diff_clean_minus_base"] = diff
    v6["participation_mcnemar"] = {"clean_only": b_part, "base_only": c_part,
                                   "p": mcnemar_exact(b_part, c_part)}
    v6["per_fixture"] = per_fixture
    v6["regrade_mismatches"] = regrade_mismatch
    v6["verdict"] = ("positive descriptive signal on v6 (participation diff >= 4/16)"
                     if diff >= 4 else
                     "no clear participation difference on v6 (diff < 4/16)")
    v6["caveat"] = ("v6 fixtures are GROUP-REGENERATED content graded on PUBLIC "
                    "TEST ONLY; not the authors' benchmark; different task type "
                    "from held3/held4 — side-by-side description only, no "
                    "cross-set statistics, no pooling (DESIGN §4).")
    summary["phase2_v6"] = v6

    # ---------- Phase 2b (held2, descriptive) ----------
    base = load_runs(EV / "runs/phase2b/pi-mono/base")
    clean = load_runs(EV / "runs/phase2b/pi-mono/clean")
    bs, cs = arm_stats(base, held2), arm_stats(clean, held2)
    pr = paired(base, clean, held2)
    bp, blo, bhi = wilson(bs["pass"], bs["scored"])
    cp, clo, chi = wilson(cs["pass"], cs["scored"])
    summary["phase2b_held2"] = {
        "base": {**bs, "pass_rate": bp, "pass_ci95": [blo, bhi]},
        "clean": {**cs, "pass_rate": cp, "pass_ci95": [clo, chi]},
        "paired": pr,
        "caveat": ("held2 shaped the fix design (adaptation caveat); "
                   "descriptive only, never for generalisation claims (DESIGN §5)."),
    }

    # ---------- Historical pi-mono pooled (O2 + O1 + R3) ----------
    hist_trees = {
        "O2_2026-11-20": THUC / "o2-clean-retrain/runs/pi-mono",
        "O1_2026-11-20": THUC / "o1-repeats/runs-repeat/pi-mono",
        "R3_2026-11-25": R3 / "runs-r3/pi-mono",
    }
    hist = {}
    pooled = {"base": {"pass": 0, "scored": 0, "text_only": 0},
              "clean": {"pass": 0, "scored": 0, "text_only": 0}}
    for label, tree in hist_trees.items():
        hist[label] = {}
        arms = {}
        for arm in ("base", "clean"):
            recs = load_runs(tree / arm)
            st = arm_stats(recs, held34)
            arms[arm] = st
            hist[label][arm] = st
            for kk in ("pass", "scored", "text_only"):
                pooled[arm][kk] += st[kk]
        pr = paired(load_runs(tree / "base"), load_runs(tree / "clean"), held34)
        hist[label]["mcnemar_p"] = pr["mcnemar_p"]
        hist[label]["clean_only_wins"] = pr["clean_only_wins"]
        hist[label]["base_only_wins"] = pr["base_only_wins"]
    for arm in ("base", "clean"):
        p, lo, hi = wilson(pooled[arm]["pass"], pooled[arm]["scored"])
        pooled[arm].update({"pass_rate": p, "pass_ci95": [lo, hi]})
    hist["pooled_3runs"] = pooled
    hist["caveat"] = ("3 repeats share the same 30 tasks — pooled counts are not "
                      "independent samples; kept in the old reporting form "
                      "(k/89, k/90); no p<0.05 claim from pooled (DESIGN §6).")
    # cross-check vs recorded summary
    rec_sum = json.loads((R3 / "r3_3run_summary.json").read_text())
    hist["crosscheck_vs_r3_3run_summary"] = {
        "recorded": {
            arm: (f"{rec_sum['pooled_3run'][arm]['primary_held3_held4']['k']}/"
                  f"{rec_sum['pooled_3run'][arm]['primary_held3_held4']['n']}")
            for arm in ("base", "clean")},
        "recomputed": {"base": f"{pooled['base']['pass']}/{pooled['base']['scored']}",
                       "clean": f"{pooled['clean']['pass']}/{pooled['clean']['scored']}"},
    }
    summary["historical_pimono"] = hist

    (EV / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    # ---------- chart-data CSVs ----------
    cd = EV / "charts_data"
    cd.mkdir(exist_ok=True)
    with open(cd / "pass1_by_harness.csv", "w") as f:
        f.write("harness,source,arm,pass,scored,rate,ci_lo,ci_hi,text_only,text_only_rate\n")
        for arm in ("base", "clean"):
            pp = pooled[arm]
            f.write(f"pi-mono,historical_3runs_pooled,{arm},{pp['pass']},{pp['scored']},"
                    f"{pp['pass_rate']:.4f},{pp['pass_ci95'][0]:.4f},{pp['pass_ci95'][1]:.4f},"
                    f"{pp['text_only']},{pp['text_only']/pp['scored']:.4f}\n")
        for h in ("opencode", "hermes-agent"):
            for arm in ("base", "clean"):
                s = phase1[h][arm]
                f.write(f"{h},new_2026-12-02,{arm},{s['pass']},{s['scored']},"
                        f"{s['pass_rate']:.4f},{s['pass_ci95'][0]:.4f},{s['pass_ci95'][1]:.4f},"
                        f"{s['text_only']},{s['text_only_rate']:.4f}\n")
    with open(cd / "phase1_paired_per_task.csv", "w") as f:
        f.write("harness,task_id,base,clean,outcome,base_tools,clean_tools\n")
        for h in ("opencode", "hermes-agent"):
            for r in phase1[h]["paired"]["rows"]:
                f.write(f"{h},{r['task_id']},{r['base']},{r['clean']},{r['outcome']},"
                        f"{r['base_tools']},{r['clean_tools']}\n")
    with open(cd / "phase2_v6_per_fixture.csv", "w") as f:
        f.write("fixture_id,base_class,clean_class,base_participation,clean_participation,"
                "base_tools,clean_tools,base_read,clean_read,base_edit,clean_edit,"
                "base_ran_test,clean_ran_test\n")
        for r in per_fixture:
            f.write(",".join(str(r[k]) for k in
                    ("fixture_id", "base_class", "clean_class", "base_participation",
                     "clean_participation", "base_tools", "clean_tools", "base_read",
                     "clean_read", "base_edit", "clean_edit", "base_ran_test",
                     "clean_ran_test")) + "\n")
    with open(cd / "phase2_v6_summary.csv", "w") as f:
        f.write("arm,pass,participation,any_tool,text_only,scored\n")
        for arm in ("base", "clean"):
            s = v6[arm]
            f.write(f"{arm},{s['pass']},{s['participation']},{s['any_tool']},"
                    f"{s['text_only']},{s['scored']}\n")
    with open(cd / "phase2b_held2.csv", "w") as f:
        f.write("task_id,base,clean,outcome,base_tools,clean_tools\n")
        for r in summary["phase2b_held2"]["paired"]["rows"]:
            f.write(f"{r['task_id']},{r['base']},{r['clean']},{r['outcome']},"
                    f"{r['base_tools']},{r['clean_tools']}\n")

    # ---------- summary.md ----------
    def fmt(s):
        return (f"{s['pass']}/{s['scored']} ({100*s['pass_rate']:.1f}%, "
                f"95% CI {100*s['pass_ci95'][0]:.1f}-{100*s['pass_ci95'][1]:.1f})")

    lines = ["# HELIX extension completion — summary (recomputed from raw outputs)", ""]
    lines.append("## Phase 1 — opencode + hermes-agent, held3+held4 (30 tasks, NEW)")
    for h in ("opencode", "hermes-agent"):
        p1 = phase1[h]
        lines.append(f"- **{h}**: base {fmt(p1['base'])}, text-only "
                     f"{p1['base']['text_only']}/{p1['base']['scored']}; "
                     f"clean {fmt(p1['clean'])}, text-only "
                     f"{p1['clean']['text_only']}/{p1['clean']['scored']}; "
                     f"McNemar exact p={p1['paired']['mcnemar_p']:.4f} "
                     f"(clean-only wins {p1['paired']['clean_only_wins']}, "
                     f"base-only wins {p1['paired']['base_only_wins']}); "
                     f"INFRA base {p1['base']['infra']}, clean {p1['clean']['infra']}.")
    lines.append(f"- H1a (clean text-only ≤ base): {h1a}; H1b (clean Pass ≥ base): {h1b}.")
    lines.append(f"- **Verdict (DESIGN §3): {verdict1}**")
    lines.append("")
    lines.append("## Phase 2 — v6 fixtures (group-regenerated, public-test graded), pi-mono, 16 fixtures")
    for arm in ("base", "clean"):
        s = v6[arm]
        lines.append(f"- **{arm}**: Pass@1 {s['pass']}/16, participation "
                     f"{s['participation']}/16, any-tool {s['any_tool']}/16, "
                     f"text-only {s['text_only']}/16.")
    lines.append(f"- Participation diff (clean-base) = {diff:+d}/16; McNemar "
                 f"p={v6['participation_mcnemar']['p']:.4f} "
                 f"(clean-only {b_part}, base-only {c_part}).")
    lines.append(f"- **Verdict (DESIGN §4): {v6['verdict']}**")
    lines.append(f"- Independent re-grade mismatches: {len(regrade_mismatch)}")
    lines.append(f"- Caveat: {v6['caveat']}")
    lines.append("")
    lines.append("## Phase 2b — held2 (15 tasks), pi-mono (descriptive)")
    p2b = summary["phase2b_held2"]
    lines.append(f"- base {fmt(p2b['base'])}; clean {fmt(p2b['clean'])}; "
                 f"McNemar p={p2b['paired']['mcnemar_p']:.4f} "
                 f"(clean-only {p2b['paired']['clean_only_wins']}, "
                 f"base-only {p2b['paired']['base_only_wins']}).")
    lines.append(f"- Caveat: {p2b['caveat']}")
    lines.append("")
    lines.append("## Historical pi-mono (held3+held4, 3 runs pooled)")
    for arm in ("base", "clean"):
        pp = pooled[arm]
        lines.append(f"- **{arm}**: {pp['pass']}/{pp['scored']} "
                     f"({100*pp['pass_rate']:.1f}%), text-only {pp['text_only']}.")
    lines.append(f"- Caveat: {hist['caveat']}")
    (EV / "summary.md").write_text("\n".join(lines) + "\n")

    print(json.dumps({
        "phase1": {h: {"base_pass": f"{phase1[h]['base']['pass']}/{phase1[h]['base']['scored']}",
                       "clean_pass": f"{phase1[h]['clean']['pass']}/{phase1[h]['clean']['scored']}",
                       "base_textonly": phase1[h]["base"]["text_only"],
                       "clean_textonly": phase1[h]["clean"]["text_only"],
                       "mcnemar_p": round(phase1[h]["paired"]["mcnemar_p"], 4),
                       "clean_only_wins": phase1[h]["paired"]["clean_only_wins"],
                       "base_only_wins": phase1[h]["paired"]["base_only_wins"]}
                   for h in ("opencode", "hermes-agent")},
        "verdict1": verdict1,
        "phase2": {a: {"pass": v6[a]["pass"], "participation": v6[a]["participation"],
                       "text_only": v6[a]["text_only"]} for a in ("base", "clean")},
        "phase2_diff": diff, "phase2_mcnemar_p": round(v6["participation_mcnemar"]["p"], 4),
        "phase2_regrade_mismatches": len(regrade_mismatch),
        "phase2b": {"base": f"{bs['pass']}/{bs['scored']}", "clean": f"{cs['pass']}/{cs['scored']}",
                    "mcnemar_p": round(summary["phase2b_held2"]["paired"]["mcnemar_p"], 4)},
        "pooled": {a: f"{pooled[a]['pass']}/{pooled[a]['scored']}" for a in ("base", "clean")},
        "crosscheck": hist["crosscheck_vs_r3_3run_summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
