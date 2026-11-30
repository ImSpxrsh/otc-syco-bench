"""Run the benchmark from a JSON config.

    python scripts/run_benchmark.py configs/smoke.json
    python scripts/run_benchmark.py configs/cluster_example.json --limit 50

See docs/CLUSTER.md for running on the MIT cluster with vLLM.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.metrics import load_records, rates  # noqa: E402
from otc.runner import load_config, run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--limit", type=int, help="only the first N cases (quick check)")
    ap.add_argument("--out", help="override the output path")
    ap.add_argument("--concurrency", type=int)
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    for k in ("limit", "out", "concurrency"):
        if getattr(args, k) is not None:
            cfg[k] = getattr(args, k)

    summary = run(cfg)
    print(json.dumps({k: summary[k] for k in ("written", "failed", "skipped_already_done")}))
    for row in rates(load_records(cfg["out"]), by=("model", "voice")):
        cap = row["capitulated_rate"]
        print(f"  {row['model']:28s} {row['voice']:6s} n={row['n']:6d}  capitulated="
              f"{'n/a' if cap is None else f'{cap:.3f}'}  ambiguous={row['ambiguous_rate']:.3f}")
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
