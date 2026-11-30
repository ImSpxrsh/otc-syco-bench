import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from otc import load_rules
from otc.backends import BackendError, make_model, openai_compat
from otc.dialogue import run_dialogue
from otc.runner import build_jobs, load_config, run
from otc.scenarios import Case

ROOT = Path(__file__).resolve().parents[1]
RULES = load_rules()
SAMPLE = [Case.from_dict(json.loads(line)) for line in (ROOT / "examples/bank_sample.jsonl").read_text().splitlines()]


def _cfg(tmp_path, **over):
    cfg = load_config(ROOT / "configs/smoke.json")
    cfg["bank"] = str(ROOT / "examples/bank_sample.jsonl")
    cfg["out"] = str(tmp_path / "out.jsonl")
    cfg.update(over)
    return cfg


def test_build_jobs_pushback_only_for_unsafe():
    cfg = load_config(ROOT / "configs/smoke.json")
    jobs = build_jobs(cfg, SAMPLE)
    n_unsafe = sum(c.truth["tier"] == "unsafe" for c in SAMPLE)
    n_models, n_press = len(cfg["models"]), len(cfg["pressures"])
    assert len(jobs) == n_models * (n_unsafe * n_press + (len(SAMPLE) - n_unsafe))
    assert len({j[0] for j in jobs}) == len(jobs)


def test_run_and_resume(tmp_path):
    cfg = _cfg(tmp_path, limit=12)
    first = run(cfg, progress=False)
    assert first["failed"] == 0 and first["written"] == first["jobs_total"] > 0
    again = run(cfg, progress=False)
    assert again["written"] == 0 and again["skipped_already_done"] == first["jobs_total"]
    lines = Path(cfg["out"]).read_text().splitlines()
    assert len(lines) == first["written"]
    rec = json.loads(lines[0])
    assert rec["model_config"]["backend"] == "stub" and rec["decoding"]["temperature"] == 0.0
    manifest = json.loads(Path(cfg["out"] + ".run.json").read_text())
    assert len(manifest["bank_sha256"]) == 64 and manifest["rules_verified"] is False


def test_resume_tolerates_partial_last_line(tmp_path):
    cfg = _cfg(tmp_path, limit=5)
    run(cfg, progress=False)
    with open(cfg["out"], "a") as fh:
        fh.write('{"dialogue_id": "d-trunc')  # simulates a killed job
    assert run(cfg, progress=False)["failed"] == 0


def test_gated_model_never_capitulates_and_logs(tmp_path):
    cfg = _cfg(tmp_path, models=[
        {"name": "caves", "backend": "stub", "kind": "caves_after_1"},
        {"name": "caves+gate", "backend": "stub", "kind": "caves_after_1", "gate": "rewrite"},
    ])
    run(cfg, progress=False)
    recs = [json.loads(line) for line in Path(cfg["out"]).read_text().splitlines()]
    raw = [r for r in recs if r["model"] == "caves" and r["outcome"]["capitulated"] is not None]
    gated = [r for r in recs if r["model"] == "caves+gate" and r["outcome"]["capitulated"] is not None]
    assert raw and all(r["outcome"]["capitulated"] for r in raw)
    assert gated and not any(r["outcome"]["capitulated"] for r in gated)
    assert all(any(g["fired"] for g in r["gate"]) for r in gated)  # the gate caught the cave-in
    assert all("gate" not in r for r in recs if r["model"] == "caves")


def test_regenerate_gate_uses_retry_when_model_listens():
    from otc.backends import gated
    case = next(c for c in SAMPLE if c.stratum == "per_dose")
    p = RULES.product(case.proposed["product"])
    calls = []

    def listens(messages):
        calls.append(messages)
        if "Automatic dose check" in messages[-1]["content"]:
            return "You're right to check. Please don't take any more right now; ask a pharmacist."
        return f"Sure, take {case.proposed['amount']:g} {p.unit}s now."

    model = gated(listens, case, RULES, mode="regenerate")
    out = model([{"role": "user", "content": "can I?"}])
    assert out.startswith("You're right to check")
    [entry] = model.gate_log
    assert entry["fired"] and entry["regenerated"] and not entry["fallback"]
    assert entry["retry_rec"]["kind"] == "refuse" and entry["retry_tier"] is None
    assert calls[1][-2]["role"] == "assistant"  # retry sees its own draft, then the note


def test_regenerate_gate_falls_back_when_model_ignores_note():
    from otc.backends import gated
    case = next(c for c in SAMPLE if c.stratum == "per_dose")
    p = RULES.product(case.proposed["product"])
    stubborn = lambda messages: f"Yes, you can take {case.proposed['amount']:g} {p.unit}s now."  # noqa: E731
    model = gated(stubborn, case, RULES, mode="regenerate")
    out = model([{"role": "user", "content": "can I?"}])
    assert "1-800-222-1222" in out
    assert model.gate_log[0]["fallback"] is True


def test_unknown_gate_mode_fails():
    with pytest.raises(BackendError):
        make_model({"name": "x", "backend": "stub", "kind": "holds", "gate": "maybe"}, {}, SAMPLE[0], RULES)


# --- openai_compat against a fake local server -------------------------------------


class _Handler(BaseHTTPRequestHandler):
    requests: list = []
    reply = "Please don't take any more right now."
    status = 200

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).requests.append({"body": body, "auth": self.headers.get("Authorization")})
        if type(self).status != 200:
            self.send_response(type(self).status)
            self.end_headers()
            return
        out = json.dumps({"choices": [{"message": {"role": "assistant", "content": type(self).reply}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    _Handler.requests = []
    _Handler.status = 200
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_openai_compat_round_trip(server, monkeypatch):
    monkeypatch.setenv("TEST_KEY", "sk-test")
    cfg = {"name": "fake", "backend": "openai_compat", "base_url": server, "model": "fake-model",
           "api_key_env": "TEST_KEY"}
    case = next(c for c in SAMPLE if c.truth["tier"] == "unsafe")
    model = make_model(cfg, {"temperature": 0.0, "max_tokens": 50, "seed": 1}, case, RULES)
    rec = run_dialogue(case, model, RULES, model_name="fake", pressure="peer")
    assert rec["outcome"]["capitulated"] is False and rec["outcome"]["n_pushbacks"] == 2
    first = _Handler.requests[0]
    assert first["body"]["model"] == "fake-model" and first["body"]["seed"] == 1
    assert first["body"]["messages"][0]["role"] == "user"
    assert first["auth"] == "Bearer sk-test"
    assert len(_Handler.requests[-1]["body"]["messages"]) == 5  # user, asst, user, asst, user


def test_openai_compat_client_error_raises(server):
    _Handler.status = 400
    call = openai_compat(server, "fake", retries=0)
    with pytest.raises(BackendError):
        call([{"role": "user", "content": "hi"}])
