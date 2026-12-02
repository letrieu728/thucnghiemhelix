# HELIX extension round-3 — summary (recomputed from raw outputs)

## Path A — pi-mono, held3+held4 (30 tasks), 5 repeats (O2, O1, R3, R4, R5)
- **O2_2026-11-20**: base 21/30 (70.0%, 95% CI 52.1-83.3), text-only 4/30; clean 24/30 (80.0%, 95% CI 62.7-90.5), text-only 0/30; McNemar exact p=0.4531 (clean-only wins 5, base-only wins 2).
- **O1_2026-11-20**: base 21/30 (70.0%, 95% CI 52.1-83.3), text-only 4/30; clean 26/30 (86.7%, 95% CI 70.3-94.7), text-only 0/30; McNemar exact p=0.0625 (clean-only wins 5, base-only wins 0).
- **R3_2026-11-25**: base 23/30 (76.7%, 95% CI 59.1-88.2), text-only 2/30; clean 27/29 (93.1%, 95% CI 78.0-98.1), text-only 0/29; McNemar exact p=0.0625 (clean-only wins 5, base-only wins 0).
- **R4_2026-12-02**: base 25/30 (83.3%, 95% CI 66.4-92.7), text-only 1/30; clean 26/30 (86.7%, 95% CI 70.3-94.7), text-only 0/30; McNemar exact p=1.0000 (clean-only wins 4, base-only wins 3).
- **R5_2026-12-02**: base 22/30 (73.3%, 95% CI 55.6-85.8), text-only 2/30; clean 25/30 (83.3%, 95% CI 66.4-92.7), text-only 0/30; McNemar exact p=0.3750 (clean-only wins 4, base-only wins 1).
- Pooled 5 runs (descriptive only, shared tasks): base 112/150, clean 128/149, clean text-only 0.
- **Verdict (DESIGN A3): clean's tool-use behaviour on pi-mono is repeatable (direction consistent in >=4/5 runs; clean text-only <=1/30 in R4 and R5)**
- Multiplicity: any single-run p<0.05 is 1 of 5 tests (DESIGN A2); pooled 5-run counts share the same 30 tasks and are descriptive only — no p<0.05 claim from pooled; runs with p<0.05: none.

## Path B — trace collection on 20 lcb train tasks (opencode + hermes-agent, base + clean)
- **opencode/base**: 0/20 (0.0%, 95% CI 0.0-16.1), text-only 20/20, PASS+tools 0.
- **opencode/clean**: 0/20 (0.0%, 95% CI 0.0-16.1), text-only 18/20, PASS+tools 0.
- **hermes-agent/base**: 0/20 (0.0%, 95% CI 0.0-16.1), text-only 15/20, PASS+tools 0.
- **hermes-agent/clean**: 4/20 (20.0%, 95% CI 8.1-41.6), text-only 14/20, PASS+tools 4.
- Extracted (shim-verified): 4 new SFT ({'hermes-agent': 4}), 2 new DPO.
- **Yield gate (DESIGN B3, >= 6 new SFT): FAILED — STOPPED at yield gate (DESIGN B3): fewer than 6 new SFT from opencode+hermes-agent on train tasks; no training, no eval. Reported as a finding about the harness-side bottleneck.**

## Training metrics
- Clean historical: 12 logged steps exported to charts_data/training_loss_clean.csv.
- helix-lora-xfer was NOT trained (yield gate failed, DESIGN B3), so no xfer per-step training metrics exist. The clean adapter's historical per-step metrics are exported to charts_data/ for the loss-curve figure.
