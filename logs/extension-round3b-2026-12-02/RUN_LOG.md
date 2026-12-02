# Run log — HELIX extension round-3b (2026-12-02)

Pre-registered plan: `ADDENDUM.md` (this directory, written before any
GPU run) on top of `DESIGN.md` (copied from
`../extension-round3-prep-2026-12-02/`). Instruction: Triệu 2026-12-02
16:42 +07 ("làm đủ để train"). Round-3 Path A not redone;
`helix-lora-clean` not retrained; round-2 adapter untouched.

## Setup

- Copied tooling from `../extension-round3-2026-12-02/` into this dir:
  `run_driver.py`, `tasks.json` (65 tasks), `tasks_manifest.json`,
  `prompt_template.txt`, `tasks_lcb.txt`, `tasks_held34.txt`,
  `verify_scoring.py`, `warmup.py`, `extract_data_xfer.py`,
  `build_data_xfer.py`, `train_lora_xfer.py`,
  `01_modal_vllm_rebuild_C_xfer.py`, `analyze_round3.py`,
  `make_charts_round3.py`; `DESIGN.md` + `billing_before.json` from
  the prep dir.
- Prepared (compile-checked) before any GPU run:
  `extract_data_xfer_r2.py` (multi-root, arm tags, SFT dedupe by
  sha256(task_id+content), DPO ≤1 pair/(harness,task), `.attempt`
  dirs excluded; diff `extract_data_xfer_r2.diff`),
  `01_modal_vllm_rebuild_C_sample.py` (standard serve + proxy override
  `payload["temperature"] = 0.7` for `helix-lora-clean`; diff
  `serve_sample.diff`; never deployed), `analyze_round3b.py`,
  `make_charts_round3b.py`.
- Opening billing snapshot: `billing_before_round3b.json` — December
  metered $4.7628, billed $0.00 (billing-read variance vs round-3
  delayed read $4.8028). Ceiling: December metered ≤ $9.9714.

## Stage 2a — collection round 2 (realtool, 20 lcb × opencode+hermes-agent)

- Deployed the standard serve script (`modal_deploy.log`, 09:45 UTC);
  warmup OK in 62.6 s (`warmup_stage2a.log`; adapters helix-lora,
  helix-lora-realtool, helix-lora-clean).
- Sweeps (`runs/collect2a/`): opencode/realtool **3 PASS+tools**
  (lcb_001_two_sum, lcb_008_merge_intervals,
  lcb_014_daily_temperatures), 17 FAIL, 0 INFRA;
  hermes-agent/realtool **6 PASS+tools** (lcb_004, lcb_005, lcb_006,
  lcb_010, lcb_013, lcb_018), 13 FAIL, 1 INFRA
  (lcb_009_word_break, harness_error, 294.76 s) → rerun once → FAIL
  (scored; first attempt archived as `.attempt1`,
  `REPLACEMENTS.log`; log `rerun_collect2a_hermes_realtool_lcb_009.log`).
- Billing after 2a: metered $5.0628 (+$0.30), billed $0.00
  (`billing_after_2a.json`).
- Extraction (`extract_data_xfer_r2.py` → `data-xfer-new2/`): **9 new
  SFT** (6 hermes-agent + 3 opencode), **0 DPO** (single arm per
  harness in round 2), 0 duplicates dropped. One bug fixed during the
  run: the archived `.attempt1` dir initially collided with the scored
  run; the script now excludes `.attempt` dirs.
- **Cumulative gate: 4 (round 1) + 9 = 13 ≥ 6 → PASSED after stage
  2a. Stages 2b/2c (clean temp-0.7 sampling) skipped** per ADDENDUM
  §1 sequential design; the sampling-diversity check is therefore
  not applicable (stated plainly in RESULTS.md).
- Data built (`build_data_xfer.py`, diff saved → `data-xfer/`):
  **37 SFT** (24 pi-mono + 10 hermes-agent + 3 opencode), **7 DPO**
  (5 pi-mono + 2 hermes-agent), 16 unique SFT tasks, 0 dropped at
  merge; `manifest.json` + `provenance.json` written (asserts 0
  task_ids outside `lcb_*`). Serve app stopped after 2a
  (`app_stop_after_2a.log`, 10:03 UTC).

## Training — helix-lora-xfer (once)

- `train_lora_xfer.py` patched only in `LOCAL_DATA_DIR` → this dir's
  `data-xfer/` (diff saved). Run via `modal run train_lora_xfer.py`
  (`train_xfer.log`, EXIT=0, ~186 s, no retry). Run id
  **20261202T100346-49f4f2a6**: SFT 15 steps loss **1.141 → 0.3761**,
  DPO 3 steps loss **0.6931 → 0.6148**; adapter saved to
  `/vol/checkpoints/helix-lora-xfer`, volume committed;
  `training_runs/20261202T100346-49f4f2a6/loss_history.json`
  (+ `metadata.json`, `versions.json`) saved locally.
- Billing after training: metered $5.2527 (+$0.19), billed $0.00
  (`billing_after_train.json`); ≈$4.72 remained under the ceiling.

## Eval — 270 cells (30 held3+held4 × 3 harnesses × base/clean/xfer)

- Deployed the xfer serve variant (`modal_deploy_xfer.log`, 10:06
  UTC); warmup OK in 66.7 s (`warmup_eval.log`; adapters helix-lora,
  helix-lora-realtool, helix-lora-clean, helix-lora-xfer; shim
  enabled). Clock-start epoch 1796206015 (`clock_start_eval.txt`),
  spend cap $4.72.
- pi-mono block (chained sweeps base → clean → xfer, logs
  `eval_pi-mono_<arm>.log`): base 24/30 PASS (text-only 3), clean
  23/29 scored (text-only 0, 1 INFRA), xfer 23/27 scored (text-only
  0, 3 INFRA). INFRA reruns (each exactly once, logs
  `rerun_eval_pimono_*.log`): clean/held4_002 → PASS;
  xfer/held3_006 → PASS; xfer/held4_002 → PASS; xfer/held4_003 →
  PASS. Final pi-mono: base 24/30, clean 24/30, xfer 26/30.
  Billing after block: metered $6.4595 (+$1.21), billed $0.00
  (`billing_after_eval_pimono.json`).
- opencode block (logs `eval_opencode_<arm>.log`): base 0/30
  (text-only 30), clean 3/30 (text-only 25), xfer 10/30 (text-only
  16); 0 INFRA. Billing after block: metered $7.1895 (+$0.73),
  billed $0.00 (`billing_after_eval_opencode.json`).
- hermes-agent block (logs `eval_hermes-agent_<arm>.log`): base 5/30
  (text-only 16), clean 6/30 (text-only 18), xfer 19/29 scored
  (text-only 7, 1 INFRA). INFRA rerun: xfer/held3_011 → FAIL
  (scored; log `rerun_eval_hermes_xfer_held3_011.log`). Final
  hermes-agent xfer: 19/30, text-only 7. Billing after block:
  metered $8.0995 (+$0.91), billed $0.00 (`billing_after_eval.json`).

## Shutdown

- `modal app stop --yes helix-vllm-engine` (`app_stop_final.log`,
  12:39 UTC); verified stopped with 0 tasks (`modal app list`; the
  first post-stop snapshot briefly showed 1 draining task, the
  re-check 0).
- Billing delayed read ≈60 s later: **$8.1395**
  (`billing_after.json`). Round-3b metered delta **+$3.3367**;
  round 3 + round-3b combined **+$6.1681** vs baseline $1.9714 —
  under the $8 hard ceiling. Billed **$0.00** at every checkpoint.

## Post-processing (offline, no GPU)

1. `verify_scoring_r3b.py` (glob adapted to the 4-level layout; diff
   `verify_scoring_r3b.diff`; the round-3 copy checked 0 cells here):
   checked=310, infra_skipped=0, mismatches=0, hash_mismatches=0
   (`verify_scoring.log`).
2. `analyze_round3b.py`: independent recomputation from raw outputs
   (`summary.json`, `summary.md`, `charts_data/*.csv`) — collection
   summary + cumulative gate, xfer training metrics exported to
   `charts_data/training_loss_xfer.csv`, eval 3×3 Pass@1/text-only
   with Wilson 95% CIs, McNemar exact xfer-vs-base / xfer-vs-clean /
   clean-vs-base, H-xfer verdicts (all three criteria MET).
3. `make_charts_round3b.py` (system python3, matplotlib 3.6.3): 8
   figures (PNG 300 dpi + PDF) from the saved CSVs only — eval
   Pass@1/text-only by harness × arm, collection round-1+2 bars,
   per-task heatmaps (eval + collect2), xfer training-loss line chart
   with clean SFT overlay, paired win/loss xfer-vs-base and
   xfer-vs-clean.
4. `RESULTS.md`: final report (Vietnamese).

## Incidents

- One runtime restart killed the opencode/base eval sweep at task
  18/30 (17 `result.json` already saved). Recovered by resume with
  the same command (logs appended, both attempts in
  `eval_opencode_base.log`) — no cell lost or double-counted; the
  partial task was re-run from a fresh workspace by the driver.
- 6 INFRA cells total (all harness_error): 1 in collection 2a, 4 in
  pi-mono eval, 1 in hermes-agent eval; each rerun exactly once and
  resolved to a scored result. No cell remains INFRA.
- Several xfer eval cells ran long (multi-step tool use; e.g.
  pi-mono/xfer held3_004 PASS after 506.68 s; opencode/xfer
  held3_013 FAIL after 301.66 s) — all within the 600 s CLI timeout
  except those classified INFRA above.
- No billing anomalies; no other Modal apps touched; training ran
  exactly once (no retry); `helix-lora-clean` not retrained; round-2
  adapter and prior evidence dirs untouched.
