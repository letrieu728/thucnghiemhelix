#!/usr/bin/env python3
"""Build data-xfer2/ for helix-lora-xfer2 training (round-3c fix round,
2026-12-02). Merges round-3b data-xfer (37 SFT + 7 DPO, verbatim lines)
with round-3 multi-harness extraction (data-xfer-new3/, from
extract_data_xfer_r3.py; already deduped against data-xfer at extraction,
re-deduped here by sha256(task_id + assistant content) as a safety net).
Writes data-xfer2/sft_data.jsonl, dpo_pairs.jsonl, manifest.json,
provenance.json. Refuses to run if any record's task_id is not lcb_*.

Round-3b header: Build data-xfer/ for helix-lora-xfer training (round-3b, 2026-12-02).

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

EV = Path("/home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02")
OLD = Path("/home/hatch/workspace/helix-eval/logs/extension-round3b-2026-12-02/data-xfer")
NEW3 = EV / "data-xfer-new3"
OUT = EV / "data-xfer2"
OUT.mkdir(parents=True, exist_ok=True)


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    old_sft = read_jsonl(OLD / "sft_data.jsonl")
    old_dpo = read_jsonl(OLD / "dpo_pairs.jsonl")
    new3_sft = read_jsonl(NEW3 / "sft_data.jsonl")
    new3_dpo = read_jsonl(NEW3 / "dpo_pairs.jsonl")
    assert len(old_sft) == 37 and len(old_dpo) == 7, (len(old_sft), len(old_dpo))

    # Cross-source SFT dedupe by sha256(task_id + assistant content).
    def sft_key(rec):
        content = rec["messages"][-1]["content"]
        return hashlib.sha256((rec["task_id"] + "\n" + content).encode()).hexdigest()

    sft, seen, dropped = [], set(), []
    for rec in old_sft + new3_sft:
        k = sft_key(rec)
        if k in seen:
            dropped.append(rec["task_id"])
            continue
        seen.add(k)
        sft.append(rec)
    new_sft = new3_sft
    # DPO dedupe by sha256(task_id + chosen + rejected) as a safety net.
    def dpo_key(rec):
        return hashlib.sha256(
            (rec["task_id"] + "\n" + rec["chosen"] + "\n" + rec["rejected"]).encode()
        ).hexdigest()

    dpo, seen_dpo, dropped_dpo = [], set(), []
    for rec in old_dpo + new3_dpo:
        k = dpo_key(rec)
        if k in seen_dpo:
            dropped_dpo.append(rec["task_id"])
            continue
        seen_dpo.add(k)
        dpo.append(rec)
    new_dpo = new3_dpo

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
        "design_basis": "extension-round3 DESIGN.md B1-B3 + extension-round3c ADDENDUM.md (pre-registered 2026-12-02)",
        "contamination_check": "0 task_ids outside lcb_* (asserted in build_data_xfer2.py)",
        "sources": {
            "round3b_data_xfer": str(OLD) + " (37 SFT + 7 DPO, verbatim; shim-parse verified per example in rounds 1-2 extraction)",
            "round3_multi_harness": str(NEW3) + " (extract_data_xfer_r3.py; xfer temp-0.0 + xfer/clean temp-0.7 rejection sampling on lcb; shim-parse verified per example; deduped vs data-xfer)",
        },
        "counts": {"sft": len(sft), "dpo": len(dpo),
                   "sft_new_round3": len(new_sft), "dpo_new_round3": len(new_dpo),
                   "sft_old": len(old_sft), "dpo_old": len(old_dpo),
                   "dpo_dropped_at_merge": dropped_dpo},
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
        "extractor": ("build_data_xfer2.py (round-3c, 2026-12-02): round-3b data-xfer "
                      "(37 SFT + 7 DPO; pi-mono lcb + round-1/2 opencode/hermes-agent lcb "
                      "traces, shim-parse verified) + round-3 opencode/hermes-agent lcb "
                      "traces (extract_data_xfer_r3.py; xfer temp-0.0 + xfer/clean temp-0.7 "
                      "rejection sampling; Hermes <tool_call> reconstruction, shim-parse "
                      "verified per example; deduped vs data-xfer); "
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
    print(f"data-xfer2 built: SFT {len(sft)} (new round3 {len(new_sft)}), DPO {len(dpo)} (new round3 {len(new_dpo)})")
    print("sft_by_harness:", manifest["sft_by_harness"], "dpo_by_harness:", manifest["dpo_by_harness"])


if __name__ == "__main__":
    main()
