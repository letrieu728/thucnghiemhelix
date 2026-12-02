#!/bin/bash
set -u
cd /home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02
EP=https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
TASKS="$(cat tasks_lcb.txt)"
CLOCK=1796217087
CAP=2.20
run_sweep() {
  local subdir=$1 product=$2 model=$3 log=$4
  echo "=== SWEEP $subdir $product $model $(date -u +%H:%M:%S) ==="
  python3 run_driver_r3c.py --endpoint $EP --product $product --model $model \
    --tasks "$TASKS" --runs-subdir $subdir \
    --clock-start-epoch $CLOCK --spend-cap-usd $CAP > $log 2>&1
  echo "EXIT=$? $subdir $product $model"
}
run_sweep runs/collect3b-s1 opencode xfer collect3b-s1_opencode_xfer.log
run_sweep runs/collect3b-s1 hermes-agent xfer collect3b-s1_hermes_xfer.log
run_sweep runs/collect3b-s2 opencode xfer collect3b-s2_opencode_xfer.log
run_sweep runs/collect3b-s2 hermes-agent xfer collect3b-s2_hermes_xfer.log
run_sweep runs/collect3c-s1 opencode clean collect3c-s1_opencode_clean.log
run_sweep runs/collect3c-s1 hermes-agent clean collect3c-s1_hermes_clean.log
run_sweep runs/collect3c-s2 opencode clean collect3c-s2_opencode_clean.log
run_sweep runs/collect3c-s2 hermes-agent clean collect3c-s2_hermes_clean.log
echo "ALL_COLLECT3BC_DONE $(date -u +%H:%M:%S)"
