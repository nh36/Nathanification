"""Stateless OpenAI Responses transport and a persistent estimated spending limit."""

import json
import os
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path

from .backend import Reply
from .resources import sha

ALLOWED = {
    "max_output_tokens", "reasoning", "temperature", "top_p", "text",
    "prompt_cache_key",
}
EXCLUDED_STATUS = {"incomplete": "length", "failed": "failed"}
MICRO = 1_000_000


def usd(value) -> Decimal:
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and amount >= 0:
            return amount
    except InvalidOperation:
        pass
    raise ValueError("USD amounts must be finite and nonnegative")


def request_body(model: str, settings: dict, system: str, payload: str) -> dict:
    if set(settings) - ALLOWED:
        raise ValueError("Unsupported or stateful OpenAI settings in the plan")
    maximum = settings.get("max_output_tokens")
    if type(maximum) is not int or not 16 <= maximum <= 128_000:
        raise ValueError("Set max_output_tokens between 16 and 128000")
    return dict(settings, instructions=system, input=payload, model=model, store=False)


def pricing_rates(prices: dict, model: str) -> tuple[Decimal, ...]:
    if model not in prices:
        raise ValueError("Set prices for each requested model before dispatch")
    pricing = prices[model]
    in_rate, out_rate = usd(pricing["input"]), usd(pricing["output"])
    cached_rate = usd(pricing.get("cached_input", in_rate))
    short_write = usd(pricing.get("cache_write_30m", in_rate))
    long_write = usd(pricing.get("cache_write_12h", short_write))
    if not (0 < in_rate <= short_write <= long_write and 0 < out_rate
            and cached_rate <= in_rate):
        raise ValueError("Invalid OpenAI prices")
    return in_rate, out_rate, cached_rate, short_write, long_write


def request_reservation(serialized: str, maximum: int, long_write: Decimal,
                        out_rate: Decimal) -> Decimal:
    # Bytes plus framing allowance deliberately overestimates ordinary text token counts.
    input_bound = len(serialized.encode()) + 1024
    if input_bound > 250_000:
        raise ValueError("Split the input into smaller units; only short-context rates apply")
    estimate = (input_bound * long_write + maximum * out_rate) / MICRO
    return estimate.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)


class Budget:
    """Persist reservations before attempting paid requests, including ambiguous failures."""

    def __init__(self, path: Path, limit):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600), "wb"):
            pass
        self.path = path
        self.limit = int(usd(limit) * MICRO)
        if self.limit <= 0:
            raise ValueError("OpenAI max_usd must be positive")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS api_attempts ("
                "id INTEGER PRIMARY KEY, request_sha TEXT NOT NULL, model TEXT NOT NULL, "
                "estimate_micro INTEGER NOT NULL, status TEXT NOT NULL, detail TEXT)"
            )

    def reserve(self, request_sha: str, model: str, estimate: Decimal) -> int:
        micro = int((estimate * MICRO).to_integral_value(rounding=ROUND_CEILING))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            spent = db.execute(
                "SELECT coalesce(sum(estimate_micro),0) FROM api_attempts"
            ).fetchone()[0]
            if spent + micro > self.limit:
                raise OSError("OpenAI spending limit reached before dispatch; see API ledger")
            row = db.execute(
                "INSERT INTO api_attempts(request_sha,model,estimate_micro,status) "
                "VALUES(?,?,?,'reserved')", (request_sha, model, micro)
            )
            return row.lastrowid

    def finish(self, attempt: int, status: str, detail: dict, estimate: Decimal | None = None):
        with closing(sqlite3.connect(self.path)) as db, db:
            micro = None if estimate is None else int(
                (estimate * MICRO).to_integral_value(rounding=ROUND_CEILING)
            )
            db.execute(
                "UPDATE api_attempts SET status=?,detail=?,"
                "estimate_micro=coalesce(?,estimate_micro) WHERE id=?",
                (status, json.dumps(detail, sort_keys=True), micro, attempt),
            )


class OpenAIResponses:
    kind = "model"
    provider = "openai"
    identity = "openai:responses:https://api.openai.com/v1"

    def __init__(self, config: dict, ledger: Path, *, client=None):
        try:
            import openai
        except ImportError:
            raise ValueError("Install the OpenAI SDK with pip install -e '.[llm]'") from None
        self.sdk = openai
        self.sdk_version = openai.__version__
        self.timeout = float(config.get("timeout_seconds", 120))
        self.retries = config.get("max_retries", 1)
        if (not 0 < self.timeout <= 600 or type(self.retries) is not int
                or not 0 <= self.retries <= 4):
            raise ValueError("Use timeout_seconds in (0, 600] and max_retries in [0, 4]")
        self.prices = config["pricing_usd_per_million"]
        if client is None:
            key = os.environ.get("OPENAI_API_KEY")
            if not key:
                raise ValueError("Set OPENAI_API_KEY for a funded OpenAI API project")
            # Do not inherit OPENAI_BASE_URL or forward credentials through a proxy.
            import httpx

            client = openai.OpenAI(
                api_key=key, base_url="https://api.openai.com/v1",
                timeout=self.timeout, max_retries=0,
                http_client=httpx.Client(trust_env=False, follow_redirects=False),
            )
        self.client = client
        self.budget = Budget(ledger, config["max_usd"])

    def verify_model(self, model: str) -> str:
        try:
            return self.client.models.retrieve(model).id
        except self.sdk.APIError as exc:
            raise ValueError(
                f"OpenAI model lookup failed ({type(exc).__name__}, "
                f"status {getattr(exc, 'status_code', 'unavailable')}); "
                "check API project access and credentials"
            ) from None

    def generate(self, model: str, settings: dict, system: str, payload: str, *,
                 save_response: Callable[[str], None] | None = None) -> Reply:
        body = request_body(model, settings, system, payload)
        in_rate, out_rate, cached_rate, short_write, long_write = pricing_rates(self.prices, model)
        serialized = json.dumps(body, ensure_ascii=False, sort_keys=True)
        reserve = request_reservation(serialized, body["max_output_tokens"], long_write, out_rate)
        for index in range(self.retries + 1):
            attempt = self.budget.reserve(sha(serialized), model, reserve)
            start = time.monotonic()
            try:
                if save_response is None:
                    response = self.client.responses.create(**body)
                else:
                    raw = self.client.responses.with_raw_response.create(**body)
                    save_response(raw.text)
                    response = raw.parse()
            except self.sdk.APIError as exc:
                status = getattr(exc, "status_code", None)
                self.budget.finish(attempt, "api_error", {
                    "type": type(exc).__name__, "status": status,
                    "request_id": getattr(exc, "request_id", None),
                    "elapsed_seconds": time.monotonic() - start,
                })
                retryable = isinstance(exc, self.sdk.APIConnectionError) or (
                    status in (408, 409, 429) or (status is not None and status >= 500)
                )
                if getattr(exc, "code", None) == "insufficient_quota":
                    retryable = False
                if index == self.retries or not retryable:
                    label = type(exc).__name__
                    raise OSError(f"OpenAI request failed ({label}, status {status})") from None
                time.sleep(min(2 ** index, 8))
                continue
            usage = response.usage.model_dump() if response.usage else {}
            cost = None
            basis = "reserved estimate; usage unavailable"
            # The requested ID must meter at the declared tariff, even if the API names a snapshot.
            if "input_tokens" in usage and "output_tokens" in usage:
                details = usage.get("input_tokens_details") or {}
                cached = details.get("cached_tokens") or 0
                writes = details.get("cache_write_tokens") or 0
                tiers = details.get("cache_write_tokens_details") or {}
                short_tokens = tiers.get("ttl_30m_tokens") or 0
                long_tokens = tiers.get("ttl_12h_tokens") or 0
                if short_tokens + long_tokens != writes:
                    short_tokens, long_tokens = 0, writes
                ordinary = usage["input_tokens"] - cached - writes
                if ordinary >= 0:
                    cost = (ordinary * in_rate + cached * cached_rate
                            + short_tokens * short_write + long_tokens * long_write
                            + usage["output_tokens"] * out_rate) / MICRO
                    basis = "estimated from reported token usage and configured tariffs"
            result = Reply(
                response.output_text, response.model, usage,
                float(cost) if cost is not None else None,
                None if response.status == "completed"
                else EXCLUDED_STATUS.get(response.status, response.status or "unknown"),
                response_id=response.id, request_id=response._request_id,
                cost_source=basis, billing_model=model,
            )
            self.budget.finish(attempt, response.status or "unknown", {
                "response_id": result.response_id, "request_id": result.request_id,
                "returned_model": result.model, "usage": usage, "cost_source": basis,
                "elapsed_seconds": time.monotonic() - start,
                "output_sha256": sha(result.text),
            }, cost)
            return result
        raise AssertionError("Retry loop exhausted")
