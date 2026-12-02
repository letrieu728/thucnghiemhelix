# RUN_REGISTRY — round-3c (740 cells: 200 collection + 540 eval)

Every cell = one `result.json` under `runs/<stage>/<product>/<arm>/<task_id>/`. All 740 scored; 0 INFRA remaining after single reruns. Verification: `verify_scoring_r3c.py` → checked=740, mismatches=0, hash_mismatches=0.

## Collection round 3 (20 lcb train tasks × 2 harnesses = 40 cells/stage)

| Stage dir | Arm / method | Serve | opencode PASS+tools | hermes PASS+tools | INFRA (rerun → scored) |
|---|---|---|---|---|---|
| `runs/collect3a/` | xfer @ temp 0.0 | standard | 5/20 | 11/20 | 0 |
| `runs/collect3b-s1/` | xfer @ temp 0.7, sample 1 | sampling | 3/20 | 8/20 | 0 |
| `runs/collect3b-s2/` | xfer @ temp 0.7, sample 2 | sampling | 8/20 | 9/20 | 0 |
| `runs/collect3c-s1/` | clean @ temp 0.7, sample 1 | sampling | 1/20 | 3/20 | 1 (hermes lcb_003 → FAIL) |
| `runs/collect3c-s2/` | clean @ temp 0.7, sample 2 | sampling | 0/20 | 2/20 | 0 |
| **Total** | | | **17** | **33** | **1** |

Extraction: `data-xfer-new3/` (50 SFT + 25 DPO; `manifest_new3.json`). Merged training set: `data-xfer2/` (87 SFT + 32 DPO; `manifest.json`).

## Training

| Adapter | Run id | Data | SFT | DPO | Artifacts |
|---|---|---|---|---|---|
| `helix-lora-xfer2` | `20261202T143026-f5dc791a` | data-xfer2 (87+32, lcb only) | 33 steps, 1.2831→0.2637 | 12 steps, 0.6931→0.4335 | `training_runs/20261202T143026-f5dc791a/` (loss_history.json, metadata.json); weights `/vol/checkpoints/helix-lora-xfer2` |

## Eval (30 held3+held4 × 3 harnesses × 3 arms = 270 cells/repeat)

Repeat 1: `runs/eval-r1/` — pi-mono base 24, xfer 27, xfer2 27; opencode 0/7/12; hermes 2/13/15. INFRA 9 → all rerun once, scored.
Repeat 2: `runs/eval-r2/` — pi-mono base 21, xfer 24, xfer2 24; opencode 0/9/19; hermes 5/14/20. INFRA 9 → all rerun once, scored.

Pooled (60 cells/arm/harness): pi-mono 45/51/51; opencode 0/16/31; hermes 7/27/35. Text-only pooled: pi-mono 3/0/1; opencode 60/32/14; hermes 39/25/16.

Per-cell detail: `charts_data/eval_per_task.csv`, `charts_data/eval_summary.csv`, `charts_data/eval_paired.csv`, `charts_data/eval_paired_pooled.csv`. Collection per-task: `charts_data/collect3_per_task.csv`, `charts_data/collect3_summary.csv`, `charts_data/yield_cumulative.csv`. Training curve data: `charts_data/training_loss_xfer2.csv`.

## Scripts (all in this dir; originals in prior evidence dirs untouched)

- `run_driver_r3c.py` (diff `run_driver_r3c.diff`)
- `01_modal_vllm_rebuild_C_xfer.py` (standard serve, unmodified copy)
- `01_modal_vllm_rebuild_C_sample3c.py` (temp-0.7 proxy override; diff `serve_sample3c.diff`)
- `01_modal_vllm_rebuild_C_xfer2.py` (adds xfer2, `--max-loras 5`; diff `serve_xfer2.diff`)
- `extract_data_xfer_r3.py` (patched during extraction: shim-unverifiable → excluded+logged)
- `build_data_xfer2.py`, `train_lora_xfer2.py` (diffs saved)
- `verify_scoring_r3c.py`, `analyze_round3c.py`, `make_charts_round3c.py`
- Sweep chains: `run_collect3bc.sh`, `run_collect3bc_resume.sh`, `run_eval_r1.sh`, `run_eval_r1_resume.sh`, `run_eval_r2.sh`, `run_eval_r2_resume.sh`, `run_eval_r2_resume2.sh`, `run_reruns_r1.sh`, `run_reruns_r2.sh` (+ `*_master.log`)

## Billing snapshots

`billing_before_round3c.json` ($8.1095) → `billing_after_3a.json` ($8.5295) → `billing_after_collect.json` ($9.9895) → `billing_after_train.json` ($10.2052) → `billing_after_r1.json` ($13.6852) → `billing_final.json` ($17.0252) → `billing_final_delayed.json` ($17.0752). Billed $0.00 at every snapshot. App stop: `app_stop_final.log`.
