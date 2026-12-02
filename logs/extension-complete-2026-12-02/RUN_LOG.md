# Run log — HELIX extension completion (2026-12-02)

Execution followed `DESIGN.md` §9 order. Triệu confirmed execution
2026-12-02 12:09 +07. All times UTC unless noted (+07 = ICT).

## Setup

1. Billing baseline: metered $0.0514 (volumes only), billed $0.00,
   0 apps / 0 containers (`billing_before_phase1.json`,
   `app_list_before_deploy.log`, `clock_start_epoch.txt`).
2. Deployed `helix-vllm-engine` via the R3 serve script
   (`modal_deploy.log`). Endpoint:
   https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
3. Warmup OK in 63 s: shim_enabled=true, adapters
   [helix-lora, helix-lora-realtool, helix-lora-clean], 4 model ids
   (`warmup_phase1.log`, `warmup_phase1.json`, `v1_models_phase1.json`).

## Phase 1 — opencode (30 held3+held4 tasks, base then clean)

- Base sweep: 30/30 result.json, exit 0 (`base_full_opencode.log`).
  0 PASS, 30/30 text-only, 0 INFRA — the expected opencode floor for base
  (rebuild-fix 2026-11-18: base opencode 0/35, 34/35 no-tool).
- Clean sweep: 30/30 result.json, exit 0 (`clean_full_opencode.log`).
  2 PASS, 28/30 text-only, 0 INFRA.
- Billing checkpoint: metered $0.3814 (+$0.3300), billed $0.00
  (`billing_after_opencode.json`).

## Phase 2 driver preparation (during hermes base sweep)

No existing v6 driver supports the clean adapter (step-5 and O5 drivers
have base/realtool only). Following the O5 precedent, a minimal patched
copy was created in this directory:

- `run_v6_driver_phase2.py` = step-5 `run_v6_driver.py` with exactly four
  changes (header note; `MODEL_IDS` gains clean → helix-lora-clean; cells
  (base, clean) fixture-major; `step` tag). Full diff:
  `run_v6_driver_phase2.diff`. The step-5 original is untouched.
- `fixtures.json` copied byte-identical (sha256 b6e48c6b…, matching the
  hash O5 recorded). Prompt build, parser, tool counting, mechanism
  extraction, classification order, grading and rerun semantics unchanged.
- `python3 -m py_compile` OK.

## Phase 1 — hermes-agent (30 tasks, base then clean)

- Base sweep: driver process was killed by a runtime restart at task
  29/30 (28 result.json written; task 28 INFRA harness_error, task 29
  partial). Verified: no driver/npm process alive, endpoint /health OK,
  billed $0.00 (metered $0.7514 at that point). Resumed with the same
  command — the driver skips completed cells and re-seeds the partial
  task (same recovery as rebuild-fix 2026-11-18). Sweep completed 30/30.
  Log: `base_full_hermes-agent.log` (contains both attempts).
- INFRA reruns (max 1/cell, DESIGN §6; see `REPLACEMENTS.log`):
  - held4_013_max_path_sum (TypeError fetch failed) → rerun FAIL (scored).
    Log: `rerun_hermes_base_held4_013.log`.
  - held4_009_level_order (provider 400, prompt > 8192 tokens) → rerun
    FAIL (scored). Log: `rerun_hermes_base_held4_009.log`.
- Base final: 10 PASS, 20 FAIL, 0 INFRA; text-only 13/30.
- Clean sweep: 30/30 result.json, exit 0 (`clean_full_hermes-agent.log`).
  One INFRA: held3_013_burst_balloons (cli_timeout_600s) → rerun FAIL
  (scored). Log: `rerun_hermes_clean_held3_013.log`.
- Clean final: 7 PASS, 23 FAIL, 0 INFRA; text-only 16/30.
- Billing checkpoint: metered $1.1614 (+$1.1100 cumulative), billed $0.00
  (`billing_after_hermes.json`).

## Phase 2 — v6 fixtures (16, pi-mono, base+clean fixture-major)

- Pilot (fixture 000, both arms): mechanism verified by hand — artifacts
  complete, `verifier_modified=false`, grading files present
  (`pilot_v6.log`). Base FAIL (read solution.py, no edit); clean FAIL
  (text-only).
- Full sweep: 32/32 cells, 0 INFRA (`full_v6.log`; driver skipped the 2
  pilot cells). Base 0/16 PASS, participation 4/16, text-only 12/16.
  Clean 0/16 PASS, participation 4/16, text-only 12/16.
- Billing checkpoint: metered $1.3614 (+$1.3100 cumulative), billed $0.00
  (`billing_after_phase2.json`). Phase 2b condition (delta < $3.00) met.

## Phase 2b — held2 (15 tasks, pi-mono, base then clean)

- Task list extracted from R3 `tasks.json` (`tasks_held2.txt`); verified
  no pre-existing held2 results in the R3 tree.
- Base sweep: 15/15, 0 INFRA — 9 PASS, 6 FAIL (`base_held2_pi-mono.log`).
- Clean sweep: 15/15 — 8 PASS, 5 FAIL, 2 INFRA (held2_008, held2_015:
  provider 500 after ~330 s). Both rerun once → both PASS (scored).
  Logs: `rerun_held2_clean_held2_008.log`, `rerun_held2_clean_held2_015.log`.
- Clean final: 10 PASS, 5 FAIL, 0 INFRA; text-only 0/15.
- Billing checkpoint: metered $1.9514 (+$1.9000 cumulative), billed $0.00
  (`billing_after_phase2b.json`).

## Shutdown

- `modal app stop --yes helix-vllm-engine` (`app_stop_after.log`);
  verified stopped with 0 tasks and 0 containers
  (`app_list_verified0.log`).
- Billing after stop: $2.0114; delayed read ≈60 s later: **$2.0314**
  (`billing_delayed.json`, copied to `billing_after.json`).
  Total metered delta **+$1.9800**, billed **$0.00** at every checkpoint.

## Post-processing (offline, no GPU)

1. `verify_scoring.py` (R3 copy, in place): checked=209, mismatches=0,
   hash_mismatches=0 (`verify_scoring_phase1_phase2b.log`).
2. Outputs moved into this directory: `runs/phase1/`, `runs/phase2/`,
   `runs/phase2b/` (182 scored cells + 5 archived INFRA attempts = 187
   result.json). Today's health-check / git-status snapshots, warmup
   files and the 5 new `REPLACEMENTS.log` lines moved alongside. The R3
   tree otherwise returned to its pre-run state (pi-mono held3/held4 only).
3. `analyze.py`: independent recomputation from raw outputs
   (`summary.json`, `summary.md`, `charts_data/*.csv`), including an
   independent re-grade of all 32 v6 solutions (0 mismatches) and a
   recomputation of the historical pooled pi-mono numbers (65/90, 77/89;
   matches `r3_3run_summary.json`).
4. `make_charts.py`: 4 figures (PNG 300 dpi + PDF) from the saved CSVs.
5. `RESULTS.md`: final report (Vietnamese).

## Incidents

- Runtime restart killed the hermes base driver at task 29/30; recovered
  by resume (no cell lost, no double-run of completed cells; the partial
  task 29 was re-run from a fresh workspace by the driver).
- 5 INFRA cells total (2× provider 500, 1× fetch failed, 1× context
  overflow 400, 1× CLI timeout); each rerun exactly once per DESIGN §6
  and resolved to a scored result. No cell remains INFRA.
- No billing anomalies; no other Modal apps touched; no training run.
