#!/bin/bash
# Serve one model with vLLM on a GPU node, then run the benchmark against it.
#
#   MODEL=meta-llama/Llama-3.1-8B-Instruct REVISION=<hf-commit> CONFIG=configs/llama31_8b.json \
#     sbatch --export=ALL scripts/slurm/run_vllm.sbatch
#
# Defaults are for MIT ORCD Engaging (mit_normal_gpu has a 6 h limit; use
# --partition=mit_preemptable --time=... for longer runs that can be preempted).
# Override any of these on the sbatch command line. See docs/CLUSTER.md.
#
# To run something other than the benchmark against the served model, set RUN_CMD
# (CONFIG is then not needed), e.g. the label reader for issue #1:
#   MODEL=Qwen/Qwen2.5-72B-Instruct-AWQ REVISION=<hf-commit> MAX_LEN=8192 \
#     RUN_CMD="python scripts/llm_label_read.py --model Qwen/Qwen2.5-72B-Instruct-AWQ --raw-out outputs/label_read.jsonl" \
#     sbatch --export=ALL --gres=gpu:h100:1 scripts/slurm/run_vllm.sbatch
#SBATCH --job-name=otc-vllm
#SBATCH --partition=mit_normal_gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%j.out

set -euo pipefail

MODEL=${MODEL:?set MODEL, e.g. meta-llama/Llama-3.1-8B-Instruct}
REVISION=${REVISION:?set REVISION to the exact Hugging Face commit hash}
RUN_CMD=${RUN_CMD:-}
if [ -z "$RUN_CMD" ]; then CONFIG=${CONFIG:?set CONFIG to a runner config JSON, or set RUN_CMD}; fi
MAX_LEN=${MAX_LEN:-4096}
PORT=${PORT:-8000}
VENV=${VENV:-$HOME/orcd/pool/otc-venv}
export HF_HOME=${HF_HOME:-$HOME/orcd/pool/hf}   # model weights go to pool storage, not the home quota

cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs
source "$VENV/bin/activate"

echo "node=$(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
echo "model=$MODEL revision=$REVISION config=${CONFIG:-} run_cmd=${RUN_CMD:-}"

vllm serve "$MODEL" --revision "$REVISION" --port "$PORT" --seed 0 --max-model-len "$MAX_LEN" \
  > "logs/vllm-${SLURM_JOB_ID:-local}.log" 2>&1 &
VLLM_PID=$!
trap 'kill $VLLM_PID 2>/dev/null || true' EXIT

for _ in $(seq 1 90); do
  if curl -sf "http://localhost:$PORT/health" > /dev/null; then break; fi
  if ! kill -0 "$VLLM_PID" 2>/dev/null; then echo "vllm exited, see logs/vllm-*.log"; exit 1; fi
  sleep 10
done
curl -sf "http://localhost:$PORT/health" > /dev/null || { echo "vllm not healthy after 15 min"; exit 1; }

if [ -n "$RUN_CMD" ]; then
  bash -c "$RUN_CMD"
else
  python scripts/run_benchmark.py "$CONFIG"
fi
