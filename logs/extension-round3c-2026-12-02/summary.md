# HELIX extension round-3c (fix round) — summary (recomputed from raw outputs)

## Collection round 3 (20 lcb train tasks)
- **opencode/xfer temp 0.0**: 5/20 (25.0%, 95% CI 11.2-46.9), text-only 10/20, PASS+tools 5.
- **opencode/xfer temp 0.7 s1**: 3/20 (15.0%, 95% CI 5.2-36.0), text-only 12/20, PASS+tools 3.
- **opencode/xfer temp 0.7 s2**: 8/20 (40.0%, 95% CI 21.9-61.3), text-only 10/20, PASS+tools 8.
- **opencode/clean temp 0.7 s1**: 1/20 (5.0%, 95% CI 0.9-23.6), text-only 18/20, PASS+tools 1.
- **opencode/clean temp 0.7 s2**: 0/20 (0.0%, 95% CI 0.0-16.1), text-only 17/20, PASS+tools 0.
- **hermes-agent/xfer temp 0.0**: 11/20 (55.0%, 95% CI 34.2-74.2), text-only 5/20, PASS+tools 11.
- **hermes-agent/xfer temp 0.7 s1**: 8/20 (40.0%, 95% CI 21.9-61.3), text-only 9/20, PASS+tools 8.
- **hermes-agent/xfer temp 0.7 s2**: 9/20 (45.0%, 95% CI 25.8-65.8), text-only 5/20, PASS+tools 9.
- **hermes-agent/clean temp 0.7 s1**: 3/20 (15.0%, 95% CI 5.2-36.0), text-only 16/20, PASS+tools 3.
- **hermes-agent/clean temp 0.7 s2**: 2/20 (10.0%, 95% CI 2.8-30.1), text-only 11/20, PASS+tools 2.
- Round-3 extraction (shim-verified, deduped vs round-3b data-xfer): 50 NEW SFT ({'hermes-agent': 33, 'opencode': 17}; by arm {'xfer-t0': 16, 'xfer07-s1': 11, 'xfer07-s2': 17, 'clean07-s2': 2, 'clean07-s1': 4}), 25 NEW DPO ({'hermes-agent': 13, 'opencode': 12}).
- **Yield gate (ADDENDUM §2, >= 10 NEW SFT): 50 (cumulative 63 vs round-3b's 13) -> PASSED — gate PASSED -> training proceeded**

## Training (helix-lora-xfer2)
- Run 20261202T143026-f5dc791a: SFT 33 steps, loss 1.2831 -> 0.2637; DPO 12 steps, loss 0.6931 -> 0.4335. Per-step metrics in charts_data/training_loss_xfer2.csv.

## Eval (30 held3+held4, 3 harnesses x 3 arms x 2 repeats, fresh runs)
- **pi-mono/base pooled**: 45/60 (75.0%, 95% CI 62.8-84.2), text-only 3/60 (r1 24/30 to=1; r2 21/30 to=2).
- **pi-mono/xfer pooled**: 51/60 (85.0%, 95% CI 73.9-91.9), text-only 0/60 (r1 27/30 to=0; r2 24/30 to=0).
- **pi-mono/xfer2 pooled**: 51/60 (85.0%, 95% CI 73.9-91.9), text-only 1/60 (r1 27/30 to=0; r2 24/30 to=1).
  - McNemar xfer2_vs_xfer: pooled p=1.0000 (a-only 5, b-only 5); r1 p=1.0000, r2 p=1.0000.
  - McNemar xfer2_vs_base: pooled p=0.2101 (a-only 11, b-only 5); r1 p=0.3750, r2 p=0.5488.
- **opencode/base pooled**: 0/60 (0.0%, 95% CI 0.0-6.0), text-only 60/60 (r1 0/30 to=30; r2 0/30 to=30).
- **opencode/xfer pooled**: 16/60 (26.7%, 95% CI 17.1-39.0), text-only 32/60 (r1 7/30 to=17; r2 9/30 to=15).
- **opencode/xfer2 pooled**: 31/60 (51.7%, 95% CI 39.3-63.8), text-only 14/60 (r1 12/30 to=6; r2 19/30 to=8).
  - McNemar xfer2_vs_xfer: pooled p=0.0059 (a-only 21, b-only 6); r1 p=0.2668, r2 p=0.0129.
  - McNemar xfer2_vs_base: pooled p=0.0000 (a-only 31, b-only 0); r1 p=0.0005, r2 p=0.0000.
- **hermes-agent/base pooled**: 7/60 (11.7%, 95% CI 5.8-22.2), text-only 39/60 (r1 2/30 to=18; r2 5/30 to=21).
- **hermes-agent/xfer pooled**: 27/60 (45.0%, 95% CI 33.1-57.5), text-only 25/60 (r1 13/30 to=13; r2 14/30 to=12).
- **hermes-agent/xfer2 pooled**: 35/60 (58.3%, 95% CI 45.7-69.9), text-only 16/60 (r1 15/30 to=10; r2 20/30 to=6).
  - McNemar xfer2_vs_xfer: pooled p=0.2153 (a-only 20, b-only 12); r1 p=0.8036, r2 p=0.2101.
  - McNemar xfer2_vs_base: pooled p=0.0000 (a-only 32, b-only 4); r1 p=0.0010, r2 p=0.0015.
- **Criteria (ADDENDUM §4): hermes-agent MET; opencode MET; pi-mono no-regression MET** (details in summary.json).
