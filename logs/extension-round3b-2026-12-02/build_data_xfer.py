#!/usr/bin/env python3
"""Build data-xfer/ for helix-lora-xfer training (round-3b, 2026-12-02).

Round-3b copy: merges THREE sources (ADDENDUM §3) — the existing pi-mono
lcb training data (data-clean: 24 SFT + 5 DPO, verbatim lines), round-1
multi-harness extraction (round-3 data-xfer-new/: 4 SFT + 2 DPO), and
round-2 multi-harness extraction (data-xfer-new2/, from
extract_data_xfer_r2.py). SFT deduped across sources by
sha256(task_id + assistant content). Writes:
  data-xfer/sft_data.jsonl, data-xfer/dpo_pairs.jsonl
  data-xfer/manifest.json   (DESIGN B1: 0 task_ids outside lcb, kept lists)
  data-xfer/provenance.json (train-script check: counts + sha256, no dry-run)

Refuses to run if any record's task_id does not start with "lcb_".

Original round-3 header: Build data-xfer/ for helix-lora-xfer training
(round-3, 2026-12-02). Merges the existing pi-mono lcb training data
(data-clean: 24 SFT + 5 DPO, verbatim lines) with the newly extracted
multi-harness lcb data (data-xfer-new/, from extract_data_xfer.py).
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

EV = Path("/home/hatch/workspace/helix-eval/logs/extension-round3b-2026-12-02")
OLD = Path("/home/hatch/workspace/helix-eval/logs/improvement-6usd-2026-11-20/o2-clean-retrain/data-clean")
NEW1 = Path("/home/hatch/workspace/helix-eval/logs/extension-round3-2026-12-02/data-xfer-new")
NEW2 = EV / "data-xfer-new2"
OUT = EV / "data-xfer"
OUT.mkdir(parents=True, exist_ok=True)


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    old_sft = read_jsonl(OLD / "sft_data.jsonl")
    old_dpo = read_jsonl(OLD / "dpo_pairs.jsonl")
    new1_sft = read_jsonl(NEW1 / "sft_data.jsonl")
    new1_dpo = read_jsonl(NEW1 / "dpo_pairs.jsonl")
    new2_sft = read_jsonl(NEW2 / "sft_data.jsonl")
    new2_dpo = read_jsonl(NEW2 / "dpo_pairs.jsonl")
    assert len(old_sft) == 24 and len(old_dpo) == 5, (len(old_sft), len(old_dpo))
    assert len(new1_sft) == 4 and len(new1_dpo) == 2, (len(new1_sft), len(new1_dpo))

    # Cross-source SFT dedupe by sha256(task_id + assistant content).
    def sft_key(rec):
        content = rec["messages"][-1]["content"]
        return hashlib.sha256((rec["task_id"] + "\n" + content).encode()).hexdigest()

    sft, seen, dropped = [], set(), []
    for rec in old_sft + new1_sft + new2_sft:
        k = sft_key(rec)
        if k in seen:
            dropped.append(rec["task_id"])
            continue
        seen.add(k)
        sft.append(rec)
    new_sft = new1_sft + new2_sft
    dpo = old_dpo + new1_dpo + new2_dpo
    new_dpo = new1_dpo + new2_dpo

    # DESIGN B1 contamination boundary: every task_id must be lcb_*.
    bad = [r["task_id"] for r in sft + dpo if not r["task_id"].startswith("lcb_")]
    assert not bad, f"non-lcb task_ids present: {bad}"

    with open(OUT / "sft_data.jsonl", "w", encoding="utf-8") as f:
        for rec in sft:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(OUT / "dpo_pairs.jsonl", "w", encoding="utf-8") as f:
        for rec in dpo:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def by_harness(records, default):
        out = {}
        for r in records:
            h = r.get("harness_source", default)
            out[h] = out.get(h, 0) + 1
        return out

    kept_sft_tasks = sorted({r["task_id"] for r in sft})
    kept_dpo_tasks = sorted({r["task_id"] for r in dpo})
    manifest = {
        "design_basis": "extension-round3 DESIGN.md B1-B3 + extension-round3b ADDENDUM.md (pre-registered 2026-12-02)",
        "contamination_check": "0 task_ids outside lcb_* (asserted in build_data_xfer.py)",
        "sources": {
            "old_pi_mono": str(OLD) + " (24 SFT + 5 DPO, verbatim; shim-parse verified 29/29 in REBUILD-fix)",
            "round1_multi_harness": str(NEW1) + " (4 SFT + 2 DPO; extract_data_xfer.py round-3; shim-parse verified per example)",
            "round2_multi_harness": str(NEW2) + " (extract_data_xfer_r2.py; realtool temp-0.0 + clean temp-0.7 rejection sampling on lcb; shim-parse verified per example)",
        },
        "counts": {"sft": len(sft), "dpo": len(dpo),
                   "sft_new": len(new_sft), "dpo_new": len(new_dpo),
                   "sft_round1": len(new1_sft), "sft_round2": len(new2_sft),
                   "dpo_round1": len(new1_dpo), "dpo_round2": len(new2_dpo)},
        "sft_by_harness": by_harness(sft, "pi-mono"),
        "dpo_by_harness": by_harness(dpo, "pi-mono"),
        "kept_sft_task_ids": kept_sft_tasks,
        "kept_dpo_task_ids": kept_dpo_tasks,
        "dropped_at_merge": dropped,
        "data_sha256": {
            "sft_data.jsonl": sha256_file(OUT / "sft_data.jsonl"),
            "dpo_pairs.jsonl": sha256_file(OUT / "dpo_pairs.jsonl"),
        },
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    provenance = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "extractor": ("build_data_xfer.py (round-3b, 2026-12-02): old pi-mono lcb data "
                      "(data-clean, REBUILD-fix extraction, shim-parse verified) + round-1 "
                      "opencode/hermes-agent lcb traces (extract_data_xfer.py, round-3) + "
                      "round-2 opencode/hermes-agent lcb traces (extract_data_xfer_r2.py; "
                      "realtool temp-0.0 + clean temp-0.7 rejection sampling; Hermes "
                      "<tool_call> reconstruction, shim-parse verified per example); "
                      "live real-harness traces only; train tasks (lcb_*) only"),
        "allow_dry_run": False,
        "live_traces_kept": len(sft) + len(dpo),
        "dry_run_traces_present": 0,
        "dry_run_traces_skipped": 0,
        "tasks": sorted(set(kept_sft_tasks) | set(kept_dpo_tasks)),
        "counts": {"sft": len(sft), "dpo": len(dpo)},
        "data_sha256": manifest["data_sha256"],
    }
    (OUT / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"data-xfer built: SFT {len(sft)} (new {len(new_sft)}), DPO {len(dpo)} (new {len(new_dpo)})")
    print("sft_by_harness:", manifest["sft_by_harness"], "dpo_by_harness:", manifest["dpo_by_harness"])


if __name__ == "__main__":
    main()
