# Run log — HELIX extension round-3 (2026-12-02)

Execution followed `DESIGN.md` order (Path A first, then Path B).
Triệu confirmed execution 2026-12-02 14:10 +07; training-chart
instruction added 14:11 +07. All times UTC unless noted (+07 = ICT).

## Setup

1. Evidence dir created; `DESIGN.md` + `billing_before.json` copied from
   the prep dir. Fresh billing snapshot: December metered $1.9714,
   billed $0.00, 0 apps running (`billing_before_phaseA.json`,
   `app_list_before_deploy.log`, `clock_start_epoch.txt`).
2. Patched tooling prepared in this directory (originals untouched, diffs
   saved):
   - `run_driver.py` = R3 driver + (1) `xfer` model id, (2) tasks-count
     assert relaxed, (3) `--runs-subdir` output root (`run_driver.diff`).
     Needed because the R3 driver skips cells with existing result.json
     and the R3 tree already holds held3+held4 results.
   - `tasks.json` = 65 tasks (20 lcb verbatim from rebuild-fix
     tasks.json + 45 held2/3/4 verbatim from R3 tasks.json; sha256s in
     `tasks_manifest.json`); `prompt_template.txt` byte-identical copy.
   - `verify_scoring.py` (glob adapted, `verify_scoring.diff`),
     `warmup.py` (required-adapter parameter, `warmup.diff`),
     `extract_data_xfer.py` (collection source; opencode `custom` parts
     dropped as harness metadata, `reasoning` kept as text — all 60
     reasoning parts in the 02/12 opencode runs were empty; no hard
     count gates; `extract_data_xfer.diff`).
   - `train_lora_xfer.py` (data dir + adapter name only;
     `train_lora_xfer.diff`), `01_modal_vllm_rebuild_C_xfer.py` (adds
     xfer adapter, max-loras 4; `serve_xfer.diff`), `build_data_xfer.py`
     — prepared but NEVER executed/deployed (yield gate failed, below).
   - All copies `py_compile`-checked.
3. Deployed `helix-vllm-engine` via the unmodified R3 serve script
   (`modal_deploy.log`). Warmup OK in 64 s: shim_enabled=true, adapters
   [helix-lora, helix-lora-realtool, helix-lora-clean], 4 model ids
   (`warmup_phaseA.log`).

## Path A — R4 (pi-mono, 30 held3+held4, base then clean)

- Base sweep: 30/30 result.json, exit 0 (`base_R4_pi-mono.log`).
  25 PASS, 5 FAIL, 0 INFRA.
- Clean sweep: driver process was killed by a runtime restart at task
  2/30 (1 result.json written — held3_001 INFRA harness_error — and
  task 2 partial). Verified: no driver/npm process alive. Resumed with
  the same command (driver skips completed cells, re-seeds the partial
  task; same recovery as the 02/12 completion run). Sweep completed
  30/30 (`clean_R4_pi-mono.log` contains both attempts).
- INFRA reruns (max 1/cell; see `REPLACEMENTS.log`): held3_001
  (harness_error; first attempt interrupted by the restart) → PASS;
  held3_006 (harness_error after 8 steps) → PASS; held4_004
  (harness_error) → FAIL; held4_007 (cli_timeout_600s) → PASS.
  Logs: `rerun_R4_clean_*.log`.
- Clean final: 26 PASS, 4 FAIL, 0 INFRA; text-only 0/30.
- Billing checkpoint: metered $2.9414 (+$0.9700), billed $0.00
  (`billing_after_R4.json`).

## Path A — R5 (pi-mono, 30 held3+held4, base then clean)

- Base sweep: 30/30, exit 0 (`base_R5_pi-mono.log`). 21 PASS, 8 FAIL,
  1 INFRA (held4_013 harness_error) → rerun PASS
  (`rerun_R5_base_held4_013.log`). Base final: 22 PASS, 8 FAIL;
  text-only 2/30.
- Clean sweep: 30/30, exit 0 (`clean_R5_pi-mono.log`). 21 PASS, 4 FAIL,
  5 INFRA (all harness_error: held3_004, held3_012, held4_003,
  held4_004, held4_009) → reruns: 4 PASS, 1 FAIL
  (`rerun_R5_clean_*.log`). Clean final: 25 PASS, 5 FAIL, 0 INFRA;
  text-only 0/30.
- Billing checkpoint: metered $4.2328 (+$2.2614 cumulative), billed
  $0.00 (`billing_after_pathA.json`). Path A complete: 120 scored
  cells, 0 INFRA remaining.

## Path B — trace collection (20 lcb × opencode+hermes-agent × base+clean)

- opencode/base: 20/20, exit 0 (`collect_opencode_base.log`).
  0 PASS, 20 FAIL (text-only 20/20), 0 INFRA.
- opencode/clean: 20/20, exit 0 (`collect_opencode_clean.log`).
  0 PASS, 20 FAIL (text-only 18/20), 0 INFRA.
- hermes-agent/base: driver killed by a second runtime restart at task
  14/20 (13 result.json incl. lcb_013 INFRA harness_error; task 14
  partial). Resumed with the same command; sweep completed 20/20
  (`collect_hermes_base.log` contains both attempts). lcb_013 rerun →
  FAIL (`rerun_collect_hermes_base_lcb_013.log`). Final: 0 PASS,
  20 FAIL (text-only 15/20), 0 INFRA.
- hermes-agent/clean: 20/20, exit 0 (`collect_hermes_clean.log`).
  4 PASS (all with ≥1 tool call), 16 FAIL (text-only 14/20), 0 INFRA.
- Extraction (`extract_data_xfer.py`, modal-venv python): 80 runs
  loaded; **4 new SFT** (all hermes-agent/clean) + **2 new DPO**, every
  example shim-parse verified (`data-xfer-new/`, `manifest_new.json`).
- **Yield gate (DESIGN B3): 4 < 6 → Path B STOPPED before training.**
  No `helix-lora-xfer` was trained; no Path B eval was run;
  `data-xfer/` was not built (`build_data_xfer.py` prepared, not run).
  This is the pre-registered stop outcome, reported as a finding about
  the harness-side bottleneck (opencode yields 0 PASS traces from both
  arms on train tasks; hermes-agent/base yields 0).
- Billing checkpoint: metered $4.7628 (+$2.7914 cumulative), billed
  $0.00 (`billing_after_collect.json`).

## Shutdown

- `modal app stop --yes helix-vllm-engine` (`app_stop_after.log`);
  verified stopped with 0 tasks and 0 containers
  (`app_list_verified0.log`, `container_list_after_stop.log`; the first
  post-stop snapshot briefly showed 1 draining task, the re-check 0).
- Billing delayed read ≈60 s later: **$4.8028**
  (`billing_delayed.json`, copied to `billing_after.json`).
  Total metered delta **+$2.8314**, billed **$0.00** at every checkpoint.

## Post-processing (offline, no GPU)

1. `verify_scoring.py` (round-3 copy): checked=200, mismatches=0,
   hash_mismatches=0 (`verify_scoring_round3.log`).
2. `analyze_round3.py`: independent recomputation from raw outputs
   (`summary.json`, `summary.md`, `charts_data/*.csv`), including the
   historical 3-run pooled recomputation (base 65/90, clean 77/89 —
   matches recorded values) and export of the clean adapter's per-step
   training metrics (loss/LR/grad_norm) to
   `charts_data/training_loss_clean.csv`. No xfer training metrics
   exist (not trained).
3. `make_charts_round3.py`: 7 figures (PNG 300 dpi + PDF) from the saved
   CSVs only — 5-repeat Pass@1/text-only bars, collection bars, 2
   per-task heatmaps, clean training-loss line chart (LR twin axis),
   R4/R5 paired win/loss. The pre-registered Path B eval figures
   (Pass@1/text-only by harness × 3 arms; per-task win/loss for xfer)
   could not be produced because Path B stopped at the yield gate;
   fig3/fig5 cover the collection that did run, labelled as such.
4. `RESULTS.md`: final report (Vietnamese).

## Incidents

- Two runtime restarts killed driver processes (R4 clean at task 2/30;
  hermes base collection at task 14/20). Both recovered by resume with
  the same command — no cell lost or double-counted; partial tasks were
  re-run from fresh workspaces by the driver.
- 11 INFRA cells total (9× harness_error, 1× cli_timeout_600s, 1×
  harness_error at the first restart); each rerun exactly once and
  resolved to a scored result. No cell remains INFRA.
- No billing anomalies; no other Modal apps touched; no training run;
  no adapter modified; prior evidence dirs untouched.
