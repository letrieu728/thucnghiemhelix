#!/bin/bash
set -u
cd /home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02
EP=https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
TASKS="$(cat tasks_held34.txt)"
CLOCK=1796239368
CAP=1.80
run_sweep() {
  local product=$1 model=$2
  echo "=== EVAL-R2-RESUME $product $model $(date -u +%H:%M:%S) ==="
  python3 run_driver_r3c.py --endpoint $EP --product $product --model $model \
    --tasks "$TASKS" --runs-subdir runs/eval-r2 \
    --clock-start-epoch $CLOCK --spend-cap-usd $CAP >> eval-r2_${product}_${model}.log 2>&1
  echo "EXIT=$? eval-r2 $product $model"
}
run_sweep opencode xfer2
for model in base xfer xfer2; do
  run_sweep hermes-agent $model
done
echo "ALL_EVAL_R2_RESUME_DONE $(date -u +%H:%M:%S)"
