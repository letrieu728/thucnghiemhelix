# HELIX extension round-3b — summary (recomputed from raw outputs)

## Collection round 2, stage 2a (realtool, 20 lcb train tasks)
- **opencode/realtool**: 3/20 (15.0%, 95% CI 5.2-36.0), text-only 16/20, PASS+tools 3.
- **hermes-agent/realtool**: 6/20 (30.0%, 95% CI 14.5-51.9), text-only 11/20, PASS+tools 6.
- Round-2 extraction (shim-verified): 9 new SFT ({'hermes-agent': 6, 'opencode': 3}), 0 new DPO. Round-1: 4 SFT + 2 DPO.
- **Cumulative gate (ADDENDUM §2, >= 6 new SFT): 13 -> PASSED — cumulative gate PASSED after stage 2a -> training proceeded; stages 2b/2c (clean temp-0.7 sampling) not needed**

## Training (helix-lora-xfer)
- Run 20261202T100346-49f4f2a6: SFT 15 steps, loss 1.141 -> 0.3761; DPO 3 steps, loss 0.6931 -> 0.6148. Per-step metrics in charts_data/training_loss_xfer.csv.

## Eval (30 held3+held4, fresh runs, 3 harnesses x 3 arms)
- **pi-mono/base**: 24/30 (80.0%, 95% CI 62.7-90.5), text-only 3/30.
- **pi-mono/clean**: 24/30 (80.0%, 95% CI 62.7-90.5), text-only 0/30.
- **pi-mono/xfer**: 26/30 (86.7%, 95% CI 70.3-94.7), text-only 0/30.
  - McNemar xfer-vs-base p=0.6875 (xfer-only 4, base-only 2); xfer-vs-clean p=0.5000; clean-vs-base p=1.0000.
- **opencode/base**: 0/30 (0.0%, 95% CI 0.0-11.4), text-only 30/30.
- **opencode/clean**: 3/30 (10.0%, 95% CI 3.5-25.6), text-only 25/30.
- **opencode/xfer**: 10/30 (33.3%, 95% CI 19.2-51.2), text-only 16/30.
  - McNemar xfer-vs-base p=0.0020 (xfer-only 10, base-only 0); xfer-vs-clean p=0.0923; clean-vs-base p=0.2500.
- **hermes-agent/base**: 5/30 (16.7%, 95% CI 7.3-33.6), text-only 16/30.
- **hermes-agent/clean**: 6/30 (20.0%, 95% CI 9.5-37.3), text-only 18/30.
- **hermes-agent/xfer**: 19/30 (63.3%, 95% CI 45.5-78.1), text-only 7/30.
  - McNemar xfer-vs-base p=0.0005 (xfer-only 15, base-only 1); xfer-vs-clean p=0.0023; clean-vs-base p=1.0000.
- **H-xfer (DESIGN B6): hermes-agent MET; opencode MET; pi-mono no-regression MET** (details in summary.json).
