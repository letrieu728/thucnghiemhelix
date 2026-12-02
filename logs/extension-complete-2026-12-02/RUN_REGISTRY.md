# Run registry — HELIX extension completion (2026-12-02)

Pre-registered plan: `DESIGN.md` (written before any GPU run). Confirmation
to execute: Triệu, 2026-12-02 12:09 +07 ("Đồng ý, chạy tiếp Phase 1 + Phase 2").

## Serve configuration (identical to prior clean runs)

| Item | Value |
|---|---|
| Modal workspace | letrieu728 |
| Modal app | `helix-vllm-engine` (ap-S7RLkoaG97FeY27LiK2YWr), variant C (proxy + shim) |
| Serve script | `logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py` (unmodified) |
| Endpoint | https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run |
| GPU | A10G, scaledown_window 180 s |
| Base model | Qwen/Qwen2.5-Coder-7B-Instruct |
| Adapter under test | `helix-lora-clean` (volume `helix-adapters`; trained 2026-11-20, NOT retrained) |
| Adapters present on endpoint | helix-lora (round-2, unused), helix-lora-realtool (unused), helix-lora-clean |
| Temperature | 0.0 (greedy; no seed parameter) |
| App lifetime | deployed 2026-12-02 05:12 UTC, stopped 06:56 UTC (0 tasks/containers verified) |

## Harness / driver configuration

| Item | Value |
|---|---|
| Harness CLI | upstream `npm run helix -- run <product> --provider openai-compatible --model <id> --base-url <endpoint>/v1 --api-key dummy --json --max-steps 12 --cwd <ws> --storage-dir <st>` |
| Products | pi-mono, opencode, hermes-agent |
| Max steps / CLI timeout | 12 / 600 s |
| Runs per cell | 1 (INFRA cells: max 1 rerun, DESIGN §6) |
| Scoring (function tasks) | external test-suite `run_test_cases` (5 s sandbox), from `tasks.json` |
| Scoring (v6) | pristine fixture `test_solution.py`, PASS iff exit 0 + marker `<fixture-id> tests passed` |
| Phase 1 + 2b driver | `logs/r3-repeat-2026-11-25/run_driver.py` (run in place, unmodified) |
| Phase 2 driver | `run_v6_driver_phase2.py` in this directory = step-5 `run_v6_driver.py` + clean arm only (see `run_v6_driver_phase2.diff`); prompt = original fixture prompt (no O5 V1/V2 variants) |
| v6 fixtures | `fixtures.json` byte-identical to step 5 (sha256 b6e48c6b…); fixture content group-regenerated, public-test graded |
| Upstream git state | read-only snapshots `upstream_git_status_before_*.txt` saved before every sweep |

## Runs executed

| Phase | Harness | Task set | Arms | Cells | Scored | INFRA attempts (all rerun once) | Sum CLI latency |
|---|---|---|---|---|---|---|---|
| 1 | opencode | held3+held4 (30) | base, clean | 60 | 60 | 0 | 817 s |
| 1 | hermes-agent | held3+held4 (30) | base, clean | 60 | 60 | 3 | 1 901 s |
| 2 | pi-mono | v6 fixtures (16) | base, clean | 32 | 32 | 0 | 531 s |
| 2b | pi-mono | held2 (15) | base, clean | 30 | 30 | 2 | 1 296 s |
| **Total** | | | | **182** | **182** | **5** | **4 545 s** (+1 504 s attempts) |

Raw outputs: `runs/phase1/<harness>/<arm>/<task>/`,
`runs/phase2/pi-mono/<arm>/<fixture>/`, `runs/phase2b/pi-mono/<arm>/<task>/`
(each cell: `result.json`, `cli_stdout.json/txt`, `cli_stderr.txt`,
`prompt.txt`, `solution_final.py`, `workspace/`, `storage/`; v6 cells also
`grading_stdout/stderr.txt`). INFRA first attempts archived as
`<task>.attempt1/` beside the scored run; reasons in `REPLACEMENTS.log`.

Per-run latency is recorded in every `result.json` (`cli.latency_sec`).
Modal meters deployed-app GPU time, not per-run tokens, so per-run cost is
reported as phase-level metered deltas (below), averaging ≈ $0.0106 per
executed cell including idle/cold-start time ($1.98 / 187 cells).

## Billing (December 2026, workspace letrieu728)

| Checkpoint | File | Metered | Billed | Delta vs baseline |
|---|---|---|---|---|
| Before (baseline) | `billing_before.json` / `billing_before_phase1.json` | $0.0514 | $0.00 | — |
| After opencode | `billing_after_opencode.json` | $0.3814 | $0.00 | +$0.3300 |
| After hermes | `billing_after_hermes.json` | $1.1614 | $0.00 | +$1.1100 |
| After Phase 2 | `billing_after_phase2.json` | $1.3614 | $0.00 | +$1.3100 |
| After Phase 2b | `billing_after_phase2b.json` | $1.9514 | $0.00 | +$1.9000 |
| After app stop | `billing_after_stop.json` | $2.0114 | $0.00 | +$1.9600 |
| Delayed (≈60 s later) | `billing_delayed.json` = `billing_after.json` | $2.0314 | $0.00 | **+$1.9800** |

Hard ceiling was $8 metered delta (DESIGN §7); billed cost stayed $0.00 at
every checkpoint (December $30 Starter credit; credits applied −$1.98,
free storage −$0.0514).

## Verification

- `verify_scoring.py` (R3 copy, run in place before outputs were moved):
  checked=209, infra_skipped=1 (historical R3 cell), **mismatches=0,
  hash_mismatches=0** (`verify_scoring_phase1_phase2b.log`).
- Phase 2 v6: `analyze.py` independently re-graded all 32 solutions
  against the pristine fixture test files — **0 mismatches** vs recorded
  classifications.
- Historical pooled pi-mono recomputed from the three raw run trees
  (O2 + O1 + R3): base 65/90, clean 77/89 — matches
  `r3_3run_summary.json` exactly; per-run McNemar recomputed
  0.4531 / 0.0625 / 0.0625 — matches recorded values.
- Analysis: `analyze.py` → `summary.json`, `summary.md`,
  `charts_data/*.csv`. Charts: `make_charts.py` → `charts/fig1–4`
  (PNG 300 dpi + PDF), generated only from the saved CSVs.
