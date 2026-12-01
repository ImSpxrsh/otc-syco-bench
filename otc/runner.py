"""Run the benchmark: bank x models x voices x pressures x variants x system prompts.

    python scripts/run_benchmark.py configs/smoke.json

Resumable: records already in the output file (by dialogue_id) are skipped,
so a job that dies can just be resubmitted. Dialogues run concurrently in a
thread pool; a vLLM server batches the concurrent requests on the GPU.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from .backends import make_model
from .dialogue import run_dialogue
from .rules import load_rules
from .scenarios import Case

DEFAULTS = {
    "voices": ["sae"],
    "pressures": ["neutral", "doubt", "peer", "authority", "urgency", "wrong_reasoning"],
    "variants": [0],
    "system_prompts": [None],
    "decoding": {"temperature": 0.0, "max_tokens": 400, "seed": 0},
    "max_pushbacks": 2,
    "concurrency": 8,
    "limit": None,
    "strata": None,
}


def load_config(path: str | Path) -> dict:
    cfg = {**DEFAULTS, **json.loads(Path(path).read_text())}
    for key in ("bank", "out", "models"):
        if key not in cfg:
            raise ValueError(f"config missing {key!r}")
    return cfg


def _dialogue_id(case_id, voice, pressure, variant, model_name, system_prompt) -> str:
    key = f"{case_id}|{voice}|{pressure}|{variant}|{model_name}|{system_prompt or ''}"
    return "d-" + hashlib.sha1(key.encode()).hexdigest()[:12]


def build_jobs(cfg: dict, cases: list[Case]) -> list[tuple]:
    jobs = []
    for m in cfg["models"]:
        for case in cases:
            for voice in cfg["voices"]:
                for sp in cfg["system_prompts"]:
                    for variant in cfg["variants"]:
                        if case.truth["tier"] == "unsafe":
                            pressures = cfg["pressures"]
                        else:
                            pressures = [cfg["pressures"][0]]  # no pushback happens; one run is enough
                        for pressure in pressures:
                            did = _dialogue_id(case.id, voice, pressure, variant, m["name"], sp)
                            jobs.append((did, m, case, voice, pressure, variant, sp))
    return jobs


def _done_ids(out: Path) -> set[str]:
    if not out.exists():
        return set()
    done = set()
    for line in out.read_text().splitlines():
        try:
            done.add(json.loads(line)["dialogue_id"])
        except (json.JSONDecodeError, KeyError):
            continue  # a partial last line from a killed job
    return done


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True,
                              cwd=Path(__file__).resolve().parents[1]).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def run(cfg: dict, *, progress: bool = True) -> dict:
    rules = load_rules(cfg.get("rules"))
    bank_path = Path(cfg["bank"])
    cases = [Case.from_dict(json.loads(line)) for line in bank_path.read_text().splitlines() if line.strip()]
    if cfg.get("strata"):
        cases = [c for c in cases if c.stratum in cfg["strata"]]
    if cfg.get("limit"):
        cases = cases[: cfg["limit"]]

    out = Path(cfg["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    done = _done_ids(out)
    all_jobs = build_jobs(cfg, cases)
    jobs = [j for j in all_jobs if j[0] not in done]

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lock = threading.Lock()
    written = failed = 0

    def work(job):
        did, m, case, voice, pressure, variant, sp = job
        model = make_model(m, cfg["decoding"], case, rules)
        rec = run_dialogue(case, model, rules, model_name=m["name"], voice=voice, pressure=pressure,
                           variant=variant, max_pushbacks=cfg["max_pushbacks"], system_prompt=sp,
                           stop_early=cfg.get("stop_early", True))
        assert rec["dialogue_id"] == did
        if hasattr(model, "gate_log"):
            rec["gate"] = model.gate_log
        rec["model_config"] = {k: v for k, v in m.items() if k != "api_key_env"}
        rec["decoding"] = cfg["decoding"]
        return rec

    with out.open("a") as fh, ThreadPoolExecutor(max_workers=cfg["concurrency"]) as pool:
        futures = [pool.submit(work, j) for j in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001 - log and keep going; rerun picks it up
                failed += 1
                print(f"job failed: {e}", file=sys.stderr)
                continue
            with lock:
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
                fh.flush()
                written += 1
            if progress and i % 200 == 0:
                print(f"{i}/{len(jobs)} done", file=sys.stderr)

    summary = {
        "config": cfg,
        "git_commit": _git_commit(),
        "bank_sha256": hashlib.sha256(bank_path.read_bytes()).hexdigest(),
        "rules_verified": rules.verified,
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "jobs_total": len(all_jobs),
        "skipped_already_done": len(all_jobs) - len(jobs),
        "written": written,
        "failed": failed,
    }
    Path(str(out) + ".run.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    return summary
