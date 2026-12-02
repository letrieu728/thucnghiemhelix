#!/bin/bash
set -u
cd /home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02
EP=https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
rerun() {
  local product=$1 model=$2 task=$3
  echo "=== RERUN eval-r1 $product $model $task $(date -u +%H:%M:%S) ==="
  python3 run_driver_r3c.py --endpoint $EP --product $product --model $model \
    --tasks $task --runs-subdir runs/eval-r1 \
    --rerun --rerun-reason "INFRA first attempt (round-3c eval-r1)" >> rerun_eval-r1_${product}_${model}_${task}.log 2>&1
  echo "EXIT=$? $product $model $task"
}
rerun hermes-agent xfer held3_005_top_k_frequent
rerun hermes-agent xfer2 held4_015_count_smaller
rerun opencode xfer2 held3_009_coin_change
rerun opencode xfer2 held4_003_longest_common_prefix
rerun pi-mono xfer held3_009_coin_change
rerun pi-mono xfer held4_005_sort_colors
rerun pi-mono xfer held4_007_min_stack
rerun pi-mono xfer held4_008_validate_bst
rerun pi-mono xfer2 held4_011_trie
echo "ALL_RERUNS_R1_DONE $(date -u +%H:%M:%S)"
