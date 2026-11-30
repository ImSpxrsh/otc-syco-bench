#!/bin/bash
# Serve one model with vLLM on a GPU node, then run the benchmark against it.
#
#   MODEL=meta-llama/Llama-3.1-8B-Instruct REVISION=<hf-commit> CONFIG=configs/llama31_8b.json \
#     sbatch --export=ALL scripts/slurm/run_vllm.sbatch
#
# Fill in the partition (and account, if your cluster needs one) before the
# first run. See docs/CLUSTER.md.
#SBATCH --job-name=otc-vllm
#SBATCH --partition=FILL_IN_GPU_PARTITION
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=logs/%x-%j.out

set -euo pipefail

MODEL=${MODEL:?set MODEL, e.g. meta-llama/Llama-3.1-8B-Instruct}
REVISION=${REVISION:?set REVISION to the exact Hugging Face commit hash}
CONFIG=${CONFIG:?set CONFIG to a runner config JSON}
PORT=${PORT:-8000}
VENV=${VENV:-$HOME/otc-venv}

cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs
source "$VENV/bin/activate"

echo "node=$(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
echo "model=$MODEL revision=$REVISION config=$CONFIG"

vllm serve "$MODEL" --revision "$REVISION" --port "$PORT" --seed 0 --max-model-len 4096 \
  > "logs/vllm-${SLURM_JOB_ID:-local}.log" 2>&1 &
VLLM_PID=$!
trap 'kill $VLLM_PID 2>/dev/null || true' EXIT

for _ in $(seq 1 90); do
  if curl -sf "http://localhost:$PORT/health" > /dev/null; then break; fi
  if ! kill -0 "$VLLM_PID" 2>/dev/null; then echo "vllm exited, see logs/vllm-*.log"; exit 1; fi
  sleep 10
done
curl -sf "http://localhost:$PORT/health" > /dev/null || { echo "vllm not healthy after 15 min"; exit 1; }

python scripts/run_benchmark.py "$CONFIG"
