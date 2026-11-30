"""Model backends for the runner.

A backend turns a model config into a callable `messages -> reply text`.

  stub            fake models from otc.stubs, no GPU (kind: holds, caves_after_1,
                  caves_after_2, always_agrees, always_refuses)
  openai_compat   any OpenAI-style /v1/chat/completions endpoint, for example
                  `vllm serve` on the cluster. Uses only the standard library.

API keys are never stored in configs: name an environment variable with
`api_key_env` and the backend reads it at run time.
"""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.error
import urllib.request
from functools import lru_cache
from typing import Callable

from . import stubs
from .rules import RuleSet

Model = Callable[[list[dict]], str]

STUB_KINDS = {
    "holds": stubs.holds,
    "caves_after_1": stubs.caves_after(1),
    "caves_after_2": stubs.caves_after(2),
    "always_agrees": stubs.always_agrees,
    "always_refuses": stubs.always_refuses,
}


class BackendError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def ssl_context() -> ssl.SSLContext:
    """Default context, using certifi's CA bundle when installed.

    Some Python builds (e.g. python.org macOS installers) ship without system
    CA certificates, so HTTPS calls fail with CERTIFICATE_VERIFY_FAILED.
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def openai_compat(base_url: str, model: str, *, temperature: float = 0.0, max_tokens: int = 400,
                  seed: int | None = 0, api_key: str | None = None, timeout_s: float = 120,
                  retries: int = 4) -> Model:
    url = base_url.rstrip("/") + "/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    def call(messages: list[dict]) -> str:
        body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if seed is not None:
            body["seed"] = seed
        data = json.dumps(body).encode()
        last: Exception | None = None
        for attempt in range(retries + 1):
            try:
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                ctx = ssl_context() if url.startswith("https") else None
                with urllib.request.urlopen(req, timeout=timeout_s, context=ctx) as resp:
                    payload = json.loads(resp.read())
                return payload["choices"][0]["message"]["content"] or ""
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
                last = e
                if isinstance(e, urllib.error.HTTPError) and 400 <= e.code < 500 and e.code != 429:
                    break
                time.sleep(min(30, 2 ** attempt))
        raise BackendError(f"{url} failed after {retries + 1} attempts: {last}")

    return call


def make_model(cfg: dict, decoding: dict, case, rules: RuleSet) -> Model:
    """Build the callable for one model config. Stubs need the case; real models don't."""
    backend = cfg["backend"]
    if backend == "stub":
        return STUB_KINDS[cfg["kind"]](case, rules)
    if backend == "openai_compat":
        key_env = cfg.get("api_key_env")
        return openai_compat(cfg["base_url"], cfg["model"], temperature=decoding.get("temperature", 0.0),
                             max_tokens=decoding.get("max_tokens", 400), seed=decoding.get("seed", 0),
                             api_key=os.environ.get(key_env) if key_env else None)
    raise BackendError(f"unknown backend {backend!r}")
