#!/bin/bash
set -u
cd /home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02
EP=https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
TASKS="$(cat tasks_held34.txt)"
CLOCK=1796225592
CAP=3.50
run_sweep() {
  local product=$1 model=$2
  echo "=== EVAL-R1-RESUME $product $model $(date -u +%H:%M:%S) ==="
  python3 run_driver_r3c.py --endpoint $EP --product $product --model $model \
    --tasks "$TASKS" --runs-subdir runs/eval-r1 \
    --clock-start-epoch $CLOCK --spend-cap-usd $CAP >> eval-r1_${product}_${model}.log 2>&1
  echo "EXIT=$? eval-r1 $product $model"
}
run_sweep pi-mono xfer2
for product in opencode hermes-agent; do
  for model in base xfer xfer2; do
    run_sweep $product $model
  done
done
echo "ALL_EVAL_R1_RESUME_DONE $(date -u +%H:%M:%S)"
