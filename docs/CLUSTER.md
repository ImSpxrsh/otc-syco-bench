# Running on the MIT cluster

Written for someone who hasn't used a Slurm cluster before. The cluster name, partition, and account are unknown here. Fill them in when known and fix this doc.

## How it fits together

One Slurm job gets one GPU, starts `vllm serve` (an OpenAI-compatible server) for one model, and runs `scripts/run_benchmark.py` against it on `localhost:8000`. The runner sends many conversations at once (`concurrency`, 64 by default in the cluster config), and vLLM batches them on the GPU. Outputs land in `outputs/<name>.jsonl`. If the job dies, resubmit it: finished dialogues are skipped.

## One-time setup

```bash
ssh <kerberos>@<cluster login host>          # e.g. ORCD Engaging or SuperCloud
git clone https://github.com/ImSpxrsh/otc-syco-bench.git
cd otc-syco-bench
module avail python                          # find a Python 3.11 or 3.12 module
module load <that python module>
python -m venv ~/otc-venv
source ~/otc-venv/bin/activate
pip install -e ".[dev]" vllm
pytest -q                                    # should pass on the login node (no GPU needed)
```

Gated models (Llama, Gemma) need a Hugging Face account that accepted the license, plus `huggingface-cli login` once. The token is stored in `~/.cache/huggingface`, not in this repo.

Find a GPU partition:

```bash
sinfo -o "%P %G %l %a" | grep -i gpu
```

Put it in `scripts/slurm/run_vllm.sbatch` (`--partition=`). Add `--account=` if the cluster requires one.

## Each model

1. Generate the bank once (on the login node is fine): `python scripts/make_bank.py --n 4000 --seed 11 --out data/bank_v0.jsonl`
2. Copy `configs/cluster_example.json` to `configs/<model>.json`. Set `name`, `model` (HF id), `revision` (exact commit hash from the model page's "Files and versions"), and `out`.
3. Quick check with a few cases: add `"limit": 20` to the config, or run the script yourself with `--limit 20` inside an interactive GPU session (`srun --partition=<gpu> --gres=gpu:1 --pty bash`).
4. Submit:

```bash
MODEL=meta-llama/Llama-3.1-8B-Instruct REVISION=<hash> CONFIG=configs/llama31_8b.json \
  sbatch --export=ALL scripts/slurm/run_vllm.sbatch
```

5. Watch it: `squeue -u $USER`, `tail -f logs/otc-vllm-<jobid>.out`, `tail -f logs/vllm-<jobid>.log`.
6. When it finishes, `outputs/<name>.jsonl.run.json` has the counts, git commit and bank hash.

## Sizing

- 7-9B models fit on one A100/H100 40-80 GB. 70B needs `--tensor-parallel-size 4` and `--gres=gpu:4`. Edit the sbatch and add the flag to `vllm serve`.
- Rough job count for the full design: 4000 cases, with unsafe ones x 5 pressures, x voices x 2 variants x 2 system prompts. That's roughly 60k dialogues per model per voice. An 8B model at concurrency 64 should do that in a few hours, but measure on the smoke run first.

## Before results count

- Rule table pharmacist-verified (issue #1). `rules_verified` must be true in the run manifest.
- Pre-registration frozen (issue #8).
- Extractor validated (issue #6).
