#!/bin/bash
set -u
cd /home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02
EP=https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
rerun() {
  local product=$1 model=$2 task=$3
  echo "=== RERUN eval-r2 $product $model $task $(date -u +%H:%M:%S) ==="
  python3 run_driver_r3c.py --endpoint $EP --product $product --model $model \
    --tasks $task --runs-subdir runs/eval-r2 \
    --rerun --rerun-reason "INFRA first attempt (round-3c eval-r2)" >> rerun_eval-r2_${product}_${model}_${task}.log 2>&1
  echo "EXIT=$? $product $model $task"
}
rerun hermes-agent base held4_001_roman_to_integer
rerun hermes-agent xfer held4_004_rotate_array
rerun hermes-agent xfer2 held3_002_missing_number
rerun hermes-agent xfer2 held3_004_group_anagrams
rerun opencode xfer2 held3_006_longest_substring_no_repeat
rerun pi-mono xfer held4_005_sort_colors
rerun pi-mono xfer2 held3_008_product_except_self
rerun pi-mono xfer2 held3_009_coin_change
rerun pi-mono xfer2 held4_013_max_path_sum
echo "ALL_RERUNS_R2_DONE $(date -u +%H:%M:%S)"
