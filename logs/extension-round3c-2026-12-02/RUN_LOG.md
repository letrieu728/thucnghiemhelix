# RUN_LOG — HELIX extension FIX round (round-3c), 2026-12-02

All times UTC. Evidence dir: `~/workspace/helix-eval/logs/extension-round3c-2026-12-02/`.
Pre-registration: `ADDENDUM.md` (written before any GPU run this round). Billing workspace letrieu728, December 2026 metered; billed $0.00 at every snapshot.

## Timeline

| Time (UTC) | Step | Outcome |
|---|---|---|
| 12:51 | Billing baseline | metered $8.10952201, billed $0.00, 0 tasks/containers (`billing_before_round3c.json`) |
| ~13:00–13:30 | Scripts prepared + compile-checked, diffs saved | `run_driver_r3c.py`, serve copies (standard / sampling / xfer2), `extract_data_xfer_r3.py`, `build_data_xfer2.py`, `train_lora_xfer2.py`, `verify_scoring_r3c.py`, `analyze_round3c.py`, `make_charts_round3c.py` |
| ~13:30 | Stage 3a collection (xfer@0.0, 40 cells) | opencode 5 PASS+tools, hermes 11; 0 INFRA. Billing $8.52952336 |
| ~13:45 | Stages 3b/3c collection (sampling serve, 160 cells) | Interrupted once by runtime restart (sweep 2 at 8/20); resumed via driver skip-scored-cells (`run_collect3bc_resume.sh`). 1 INFRA (lcb_003 hermes, clean07-s1) rerun → scored FAIL. Total collection 200/200, 0 INFRA left |
| ~14:15 | Billing after collection | metered $9.98952503 (collection total +$1.88), billed $0.00 |
| ~14:20 | Extraction (`extract_data_xfer_r3.py`, modal-venv python) | **50 NEW SFT** (opencode 17, hermes 33; 0 dupes), **25 NEW DPO**; 1 shim-unverifiable DPO candidate excluded + logged (`hermes-agent lcb_009_word_break xfer-t0`). Script patched mid-run: unverifiable reconstructions now excluded+counted instead of asserting (diff updated). **Gate MET (50 ≥ 10; cumulative 63 ≥ 23)** |
| ~14:25 | `build_data_xfer2.py` | 87 SFT (pi-mono 24, hermes 43, opencode 20) + 32 DPO (5/15/12); lcb-only asserted |
| 14:30 | Training `helix-lora-xfer2` (once) | Run id `20261202T143026-f5dc791a`; SFT 33 steps 1.2831→0.2637, DPO 12 steps 0.6931→0.4335; adapter `/vol/checkpoints/helix-lora-xfer2`. Billing $10.20519722 |
| ~14:40 | xfer2 serve deployed | All 5 adapters warm (base + clean + realtool + xfer + xfer2), `--max-loras 5` |
| ~14:45–17:30 | Eval repeat 1 (270 cells) | Interrupted twice by runtime restarts; resumed (`run_eval_r1_resume.sh`). 9 INFRA cells rerun once each → all scored (`.attempt1` preserved). Billing after r1: $13.68520045 |
| ~17:30–20:25 | Eval repeat 2 (270 cells) | Interrupted twice; resumed (`run_eval_r2_resume.sh`, `run_eval_r2_resume2.sh`). 9 INFRA cells rerun once each → all scored |
| 20:29 | App stopped | `modal app stop --yes helix-vllm-engine` (`app_stop_final.log`); confirmed stopped, 0 tasks/containers |
| 20:30 | Final billing read | metered $17.02520145, billed $0.00 |
| ~20:35 | Delayed billing read | metered $17.07520145, billed $0.00 → **round delta +$8.97 < $10 ceiling** |
| ~20:40 | `verify_scoring_r3c.py` | 740 cells checked, **0 mismatches, 0 hash mismatches** |
| ~20:42 | `analyze_round3c.py` | summary.json/md + 8 charts_data CSVs; all pre-registered criteria MET |
| ~20:45 | `make_charts_round3c.py` | 9 figures (300-dpi PNG + PDF) in `charts/` |

## Interruptions and recovery

Five runtime restarts interrupted chained sweeps (collection 3b/3c; eval r1; eval r1-resume at the final cell; eval r2; eval r2-resume). In every case the driver skipped cells that already had a scored `result.json`, so no cell was double-recorded and no completed work was lost. Master logs: `collect3bc_master.log`, `collect3bc_resume_master.log`, `eval_r1_master.log`, `eval_r1_resume_master.log`, `eval_r2_master.log`, `eval_r2_resume_master.log`, `eval_r2_resume2_master.log`, `reruns_r1_master.log`, `reruns_r2_master.log`.

## INFRA cells

19 first-attempt INFRA cells out of 740 (2.6%): 1 in collection, 9 in eval r1, 9 in eval r2. Cause: very long generations / runaway tool loops (up to 204 tool calls in one cell) hitting the 600 s CLI timeout. Each INFRA cell was rerun exactly once per the pre-registration; all 19 scored on rerun; 0 INFRA remaining.

## Billing ledger (December 2026, workspace letrieu728)

| Snapshot | Metered | Billed |
|---|---|---|
| billing_before_round3c.json | $8.10952201 | $0.00 |
| billing_after_3a.json | $8.52952336 | $0.00 |
| billing_after_collect.json | $9.98952503 | $0.00 |
| billing_after_train.json | $10.20519722 | $0.00 |
| billing_after_r1.json | $13.68520045 | $0.00 |
| billing_final.json | $17.02520145 | $0.00 |
| billing_final_delayed.json | $17.07520145 | $0.00 |

Round-3c metered delta: **+$8.97** (ceiling $10). December credit remaining ≈ $12.9.

## Constraints honored

- `helix-lora-xfer`, `helix-lora-clean`, round-2 adapter untouched; prior evidence dirs read-only.
- `helix-lora-xfer2` trained exactly once; no technical retry needed.
- Train tasks only in training data (lcb_* asserted); eval tasks never used for training.
- No deck/report/script/Canva edits; no GitHub push.
