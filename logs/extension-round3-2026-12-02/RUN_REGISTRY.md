# Run registry — HELIX extension round-3 (2026-12-02)

Pre-registered plan: `DESIGN.md` (written 2026-12-02 in
`../extension-round3-prep-2026-12-02/`, copied here before any GPU run).
Confirmation to execute: Triệu, 2026-12-02 14:10 +07 ("Chạy cả hai đường
theo kế hoạch"). Additional instruction (14:11 +07): save training charts
(per-step loss/LR to data files; paper-style line charts + heatmaps).

## Serve configuration (identical to prior clean runs)

| Item | Value |
|---|---|
| Modal workspace | letrieu728 |
| Modal app | `helix-vllm-engine` (ap-Kx8sFKv5u6BuCvifxoY5aa), variant C (proxy + shim) |
| Serve script | `logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py` (unmodified; the xfer copy `01_modal_vllm_rebuild_C_xfer.py` was prepared but never deployed — Path B stopped at the yield gate) |
| Endpoint | https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run |
| GPU | A10G, scaledown_window 180 s |
| Base model | Qwen/Qwen2.5-Coder-7B-Instruct |
| Adapters present on endpoint | helix-lora (round-2, unused), helix-lora-realtool (unused), helix-lora-clean |
| Temperature | 0.0 (greedy; no seed parameter) |
| App lifetime | deployed 2026-12-02 07:12 UTC, stopped 09:38 UTC (0 tasks/0 containers verified) |

## Harness / driver configuration

| Item | Value |
|---|---|
| Harness CLI | upstream `npm run helix -- run <product> --provider openai-compatible --model <id> --base-url <endpoint>/v1 --api-key dummy --json --max-steps 12 --cwd <ws> --storage-dir <st>` |
| Products | pi-mono (Path A), opencode + hermes-agent (Path B collection) |
| Max steps / CLI timeout | 12 / 600 s |
| Runs per cell | 1 (INFRA cells: max 1 rerun, DESIGN §6 precedent) |
| Scoring | external test-suite `run_test_cases` (5 s sandbox), from `tasks.json` |
| Driver | `run_driver.py` in this directory = R3 driver + 3 documented changes (xfer model id; tasks-count assert relaxed; `--runs-subdir` output root). See `run_driver.diff`. Protocol (CLI argv, scoring, classification) identical. |
| Task sets | `tasks.json` here = 65 tasks (20 lcb from rebuild-fix tasks.json + 45 held2/3/4 from R3 tasks.json; objects dict-verbatim; sha256s in `tasks_manifest.json`). Path A used the 30 held3+held4 ids; collection used the 20 lcb ids. |
| Upstream git state | read-only snapshots `upstream_git_status_before_*.txt` saved before every sweep |

## Runs executed

| Stage | Harness | Task set | Arms | Cells | Scored | INFRA attempts (all rerun once) | Sum CLI latency |
|---|---|---|---|---|---|---|---|
| A/R4 | pi-mono | held3+held4 (30) | base | 30 | 30 | 0 | 642 s |
| A/R4 | pi-mono | held3+held4 (30) | clean | 30 | 30 | 4 | 1 223 s |
| A/R5 | pi-mono | held3+held4 (30) | base | 30 | 30 | 1 | 681 s |
| A/R5 | pi-mono | held3+held4 (30) | clean | 30 | 30 | 5 | 1 416 s |
| B/collect | opencode | lcb (20) | base, clean | 40 | 40 | 0 | 677 s |
| B/collect | hermes-agent | lcb (20) | base, clean | 40 | 40 | 1 | 912 s |
| **Total** | | | | **200** | **200** | **11** | **5 551 s** (+ attempts) |

Path B training and eval did NOT run: the pre-registered yield gate
(DESIGN B3, >= 6 new SFT from opencode+hermes-agent on train tasks)
failed with 4 extracted SFT (all hermes-agent/clean) + 2 DPO. No
`helix-lora-xfer` adapter was trained; `train_lora_xfer.py`,
`build_data_xfer.py` and the xfer serve copy were prepared (diffs saved)
but never executed/deployed.

Raw outputs: `runs/pathA/R4|R5/pi-mono/<arm>/<task>/`,
`runs/pathB/collect/<harness>/<arm>/<task>/` (each cell: `result.json`,
`cli_stdout.json/txt`, `cli_stderr.txt`, `prompt.txt`, `solution_final.py`,
`workspace/`, `storage/`). INFRA first attempts archived as
`<task>.attempt1/` beside the scored run; reasons in `REPLACEMENTS.log`.

Per-run latency is recorded in every `result.json` (`cli.latency_sec`).
Modal meters deployed-app GPU time, not per-run tokens, so per-run cost is
reported as stage-level metered deltas (below), averaging ≈ $0.0134 per
executed cell including idle/cold-start time ($2.83 / 211 cells).

## Billing (December 2026, workspace letrieu728)

| Checkpoint | File | Metered | Billed | Delta vs baseline |
|---|---|---|---|---|
| Before (baseline, prep) | `billing_before.json` / `billing_before_phaseA.json` | $1.9714 | $0.00 | — |
| After R4 | `billing_after_R4.json` | $2.9414 | $0.00 | +$0.9700 |
| After Path A | `billing_after_pathA.json` | $4.2328 | $0.00 | +$2.2614 |
| After collection | `billing_after_collect.json` | $4.7628 | $0.00 | +$2.7914 |
| Delayed (≈60 s after stop) | `billing_delayed.json` = `billing_after.json` | $4.8028 | $0.00 | **+$2.8314** |

Hard ceiling was $8 metered delta for both paths combined (DESIGN §1);
billed cost stayed $0.00 at every checkpoint (December $30 Starter credit).

## Verification

- `verify_scoring.py` (round-3 copy, glob adapted to this layout):
  checked=200, infra_skipped=0, **mismatches=0, hash_mismatches=0**
  (`verify_scoring_round3.log`).
- Historical pi-mono recomputed from the three raw run trees
  (O2 + O1 + R3): base 65/90, clean 77/89, per-run McNemar
  0.4531 / 0.0625 / 0.0625 — matches recorded values exactly.
- Extraction (`extract_data_xfer.py`, run with modal-venv python):
  80 collection runs loaded; 4 SFT + 2 DPO extracted, every example
  shim-parse verified against structured parts; prompt sha256 asserted.
- Analysis: `analyze_round3.py` → `summary.json`, `summary.md`,
  `charts_data/*.csv` (incl. `training_loss_clean.csv`: per-step
  loss/LR/grad_norm of the clean adapter's historical training, exported
  from its saved `loss_history.json`). Charts: `make_charts_round3.py` →
  `charts/fig1–7` (PNG 300 dpi + PDF), generated only from the saved CSVs.
