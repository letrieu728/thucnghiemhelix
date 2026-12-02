# Run registry — HELIX extension round-3b (2026-12-02)

Pre-registered plan: `ADDENDUM.md` (written 2026-12-02 in this
directory, before any GPU run) on top of `DESIGN.md`
(`../extension-round3-prep-2026-12-02/`, copied here). Instruction to
execute: Triệu, 2026-12-02 16:42 +07 ("làm đủ để train" — collect
enough data to train), superseding the round-3 yield-gate stop.
Round-3 Path A was NOT redone; `helix-lora-clean` was NOT retrained;
the round-2 adapter is untouched and remains official.

## Serve configuration (identical to prior clean runs)

| Item | Value |
|---|---|
| Modal workspace | letrieu728 |
| Modal app | `helix-vllm-engine` (variant C, proxy + shim) |
| Serve script (stage 2a) | `logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py` (unmodified) |
| Serve script (eval) | `01_modal_vllm_rebuild_C_xfer.py` (round-3 copy; same script, xfer adapter served) |
| Sampling variant (2b/2c) | `01_modal_vllm_rebuild_C_sample.py` prepared (`serve_sample.diff`) but **never deployed** — stages 2b/2c skipped |
| Endpoint | https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run |
| GPU | A10G, scaledown_window 180 s |
| Base model | Qwen/Qwen2.5-Coder-7B-Instruct |
| Adapters present on endpoint | helix-lora (round-2, unused), helix-lora-realtool, helix-lora-clean, helix-lora-xfer (eval deploy) |
| Temperature | 0.0 (greedy; no seed parameter) for every executed cell |
| App lifetime | stage 2a: deployed 2026-12-02 09:45 UTC, stopped 10:03 UTC; eval: deployed 10:06 UTC, stopped 12:39 UTC (0 tasks verified) |

## Harness / driver configuration

| Item | Value |
|---|---|
| Harness CLI | upstream `npm run helix -- run <product> --provider openai-compatible --model <id> --base-url <endpoint>/v1 --api-key dummy --json --max-steps 12 --cwd <ws> --storage-dir <st>` |
| Products | opencode + hermes-agent (collection), pi-mono + opencode + hermes-agent (eval) |
| Max steps / CLI timeout | 12 / 600 s |
| Runs per cell | 1 (INFRA cells: max 1 rerun) |
| Scoring | external test-suite `run_test_cases` (5 s sandbox), from `tasks.json` |
| Driver | `run_driver.py` (round-3 copy, unmodified in 3b). Protocol (CLI argv, scoring, classification) identical to round 3. |
| Task sets | `tasks.json` = 65 tasks (20 lcb + 45 held2/3/4; sha256s in `tasks_manifest.json`). Collection used the 20 lcb ids; eval used the 30 held3+held4 ids. |
| Spend guard | driver `--clock-start-epoch 1796206015 --spend-cap-usd 4.72` for the eval; planning rate $1.50/3600 s |

## Training configuration

| Item | Value |
|---|---|
| Script | `train_lora_xfer.py` (round-3 copy; only `LOCAL_DATA_DIR` changed to this dir's `data-xfer/` — see `train_lora_xfer.diff`) |
| Modal app | `helix-lora-training`, A100, timeout 7200 s |
| Run id | `20261202T100346-49f4f2a6` (~186 s, EXIT=0, first attempt — no retry needed) |
| Recipe | Unsloth 4-bit QLoRA + TRL SFT→DPO; r=16, alpha=32, max_seq 4096, seed 42, epochs 3; SFT lr 2.0e-4 batch 2×4; DPO lr 5.0e-6 batch 1×8; `logging_steps=1` |
| Data | `data-xfer/`: 37 SFT (24 pi-mono + 10 hermes-agent + 3 opencode) + 7 DPO (5 pi-mono + 2 hermes-agent); 16 unique train tasks; `manifest.json` + `provenance.json` (counts + sha256, 0 task_ids outside `lcb_*`) |
| Adapter | `/vol/checkpoints/helix-lora-xfer` on volume `helix-adapters` |
| Metrics | SFT 15 steps loss 1.141 → 0.3761; DPO 3 steps loss 0.6931 → 0.6148; per-step loss/LR/grad_norm in `training_runs/20261202T100346-49f4f2a6/loss_history.json` + `charts_data/training_loss_xfer.csv` |

## Runs executed

| Stage | Harness | Task set | Arms | Cells | Scored | INFRA attempts (all rerun once) | Sum CLI latency |
|---|---|---|---|---|---|---|---|
| 2a collect | opencode | lcb (20) | realtool | 20 | 20 | 0 | 300 s |
| 2a collect | hermes-agent | lcb (20) | realtool | 20 | 20 | 1 | 364 s |
| Eval | pi-mono | held3+held4 (30) | base, clean, xfer | 90 | 90 | 4 | 2 974 s |
| Eval | opencode | held3+held4 (30) | base, clean, xfer | 90 | 90 | 0 | 1 946 s |
| Eval | hermes-agent | held3+held4 (30) | base, clean, xfer | 90 | 90 | 1 | 2 439 s |
| **Total** | | | | **310** | **310** | **6** | **8 022 s** (+ attempts) |

Yield gate: round-2 extraction (`extract_data_xfer_r2.py`, shim-parse
verified, dedupe by sha256(task_id+content)) yielded 9 new SFT
(6 hermes-agent + 3 opencode) + 0 DPO; cumulative with round 1
(4 SFT + 2 DPO) = **13 ≥ 6 → gate PASSED after stage 2a**; stages
2b/2c (clean temp-0.7 sampling) skipped per the pre-registered
sequential design. Training ran exactly once; no technical retry.

Raw outputs: `runs/collect2a/<harness>/realtool/<task>/`,
`runs/eval/<harness>/<arm>/<task>/` (each cell: `result.json`,
`cli_stdout.json/txt`, `cli_stderr.txt`, `prompt.txt`,
`solution_final.py`, `workspace/`, `storage/`). INFRA first attempts
archived as `<task>.attempt1/` beside the scored run; reasons in
`REPLACEMENTS.log`.

Per-run latency is recorded in every `result.json` (`cli.latency_sec`).
Modal meters deployed-app GPU time, not per-run tokens, so per-run
cost is reported as stage-level metered deltas (below), averaging
≈ $0.0106 per executed cell including idle/cold-start time
($3.34 / 316 cells).

## Billing (December 2026, workspace letrieu728)

| Checkpoint | File | Metered | Billed | Delta |
|---|---|---|---|---|
| Round-3b opening | `billing_before_round3b.json` | $4.7628 | $0.00 | — |
| After stage 2a | `billing_after_2a.json` | $5.0628 | $0.00 | +$0.3000 |
| After training | `billing_after_train.json` | $5.2527 | $0.00 | +$0.1900 |
| After eval pi-mono | `billing_after_eval_pimono.json` | $6.4595 | $0.00 | +$1.2068 |
| After eval opencode | `billing_after_eval_opencode.json` | $7.1895 | $0.00 | +$0.7300 |
| After eval hermes-agent | `billing_after_eval.json` | $8.0995 | $0.00 | +$0.9100 |
| Delayed (≈60 s after stop) | `billing_after.json` | $8.1395 | $0.00 | +$0.0400 |

Round-3b total: **+$3.3367** from the round-3 final delayed read
($4.8028). Combined round 3 (+$2.8314) + round-3b = **+$6.1681** vs
the $1.9714 baseline — under the $8 hard ceiling (December metered
$8.1395 ≤ $9.9714). Billed cost stayed $0.00 at every checkpoint
(December $30 Starter credit). The $4.7628 opening read differs from
the round-3 delayed read $4.8028 by billing-read variance; totals are
anchored to the baseline to avoid double counting.

## Verification

- `verify_scoring_r3b.py` (glob adapted to the 4-level layout; see
  `verify_scoring_r3b.diff`): checked=310, infra_skipped=0,
  **mismatches=0, hash_mismatches=0** (`verify_scoring.log`).
- Extraction (`extract_data_xfer_r2.py`): 40 collection runs loaded;
  9 SFT + 0 DPO extracted, every example shim-parse verified; the one
  archived `.attempt1` dir was excluded after an initial collision
  (bug fixed during the run, logged).
- Analysis: `analyze_round3b.py` → `summary.json`, `summary.md`,
  `charts_data/*.csv` (incl. `training_loss_xfer.csv`: per-step
  loss/LR/grad_norm of the xfer training, exported from its saved
  `loss_history.json`). Charts: `make_charts_round3b.py` →
  `charts/fig1–8` (PNG 300 dpi + PDF), generated only from the saved
  CSVs (fig6 overlays clean's SFT curve from round-3
  `charts_data/training_loss_clean.csv`).
