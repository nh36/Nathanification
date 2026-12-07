"""Model transport. The bundled HTTP adapter only sends material to loopback."""

import json
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


@dataclass
class Reply:
    text: str
    model: str
    usage: dict
    cost: float | None = None
    finish_reason: str | None = None
    fingerprint: str | None = None
    response_id: str | None = None
    request_id: str | None = None
    cost_source: str | None = None
    billing_model: str | None = None


class Backend(Protocol):
    identity: str
    kind: str

    def generate(self, model: str, settings: dict, system: str, payload: str) -> Reply: ...


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LocalChat:
    """OpenAI-compatible local chat completion (Ollama, MLX, llama.cpp, LM Studio)."""

    kind = "model"

    def __init__(self, url: str):
        parsed = urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}
                or parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise ValueError("Model endpoint must be a local HTTP URL on loopback")
        self.identity = url.rstrip("/")
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def generate(self, model: str, settings: dict, system: str, payload: str) -> Reply:
        body = {
            **settings, "model": model, "stream": False,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": payload}],
        }
        request = Request(f"{self.identity}/chat/completions", json.dumps(body).encode(),
                          {"Content-Type": "application/json"})
        with self.opener.open(request, timeout=600) as response:
            data = json.load(response)
        choice = data["choices"][0]
        return Reply(choice["message"]["content"] or "", data.get("model") or model,
                     data.get("usage") or {}, data.get("cost"), choice.get("finish_reason"),
                     data.get("system_fingerprint"))
