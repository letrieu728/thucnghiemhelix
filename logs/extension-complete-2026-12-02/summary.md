# HELIX extension completion — summary (recomputed from raw outputs)

## Phase 1 — opencode + hermes-agent, held3+held4 (30 tasks, NEW)
- **opencode**: base 0/30 (0.0%, 95% CI 0.0-11.4), text-only 30/30; clean 2/30 (6.7%, 95% CI 1.8-21.3), text-only 28/30; McNemar exact p=0.5000 (clean-only wins 2, base-only wins 0); INFRA base 0, clean 0.
- **hermes-agent**: base 10/30 (33.3%, 95% CI 19.2-51.2), text-only 13/30; clean 7/30 (23.3%, 95% CI 11.8-40.9), text-only 16/30; McNemar exact p=0.5488 (clean-only wins 4, base-only wins 7); INFRA base 0, clean 0.
- H1a (clean text-only ≤ base): {'opencode': True, 'hermes-agent': False}; H1b (clean Pass ≥ base): {'opencode': True, 'hermes-agent': False}.
- **Verdict (DESIGN §3): behaviour does not transfer cleanly to: hermes-agent (clean text-only > base text-only there)**

## Phase 2 — v6 fixtures (group-regenerated, public-test graded), pi-mono, 16 fixtures
- **base**: Pass@1 0/16, participation 4/16, any-tool 4/16, text-only 12/16.
- **clean**: Pass@1 0/16, participation 4/16, any-tool 4/16, text-only 12/16.
- Participation diff (clean-base) = +0/16; McNemar p=1.0000 (clean-only 4, base-only 4).
- **Verdict (DESIGN §4): no clear participation difference on v6 (diff < 4/16)**
- Independent re-grade mismatches: 0
- Caveat: v6 fixtures are GROUP-REGENERATED content graded on PUBLIC TEST ONLY; not the authors' benchmark; different task type from held3/held4 — side-by-side description only, no cross-set statistics, no pooling (DESIGN §4).

## Phase 2b — held2 (15 tasks), pi-mono (descriptive)
- base 9/15 (60.0%, 95% CI 35.7-80.2); clean 10/15 (66.7%, 95% CI 41.7-84.8); McNemar p=1.0000 (clean-only 3, base-only 2).
- Caveat: held2 shaped the fix design (adaptation caveat); descriptive only, never for generalisation claims (DESIGN §5).

## Historical pi-mono (held3+held4, 3 runs pooled)
- **base**: 65/90 (72.2%), text-only 10.
- **clean**: 77/89 (86.5%), text-only 0.
- Caveat: 3 repeats share the same 30 tasks — pooled counts are not independent samples; kept in the old reporting form (k/89, k/90); no p<0.05 claim from pooled (DESIGN §6).
