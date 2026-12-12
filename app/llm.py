"""Nebius Token Factory client, JSON parsing and the live cost counter."""
from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    OpenAI,
    RateLimitError,
)

from app.config import get_settings

logger = logging.getLogger("tabiyat.llm")
cost_logger = logging.getLogger("tabiyat.cost")
PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


class ModelError(RuntimeError):
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


class ModelOutputError(ModelError):
    pass


class BudgetExceeded(ModelError):
    def __init__(self) -> None:
        super().__init__("model budget exhausted", retryable=False)


@dataclass
class Usage:
    purpose: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    estimated_usd: float
    latency_ms: int


class CostTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.calls = 0
        self.spent_usd = 0.0

    def record(self, purpose: str, prompt_tokens: int, completion_tokens: int) -> Usage:
        settings = get_settings()
        cost = (
            prompt_tokens / 1_000_000 * settings.model_input_usd_per_m
            + completion_tokens / 1_000_000 * settings.model_output_usd_per_m
        )
        with self._lock:
            self.prompt_tokens += prompt_tokens
            self.completion_tokens += completion_tokens
            self.calls += 1
            self.spent_usd += cost
            usage = Usage(
                purpose=purpose,
                model=settings.nebius_model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                estimated_usd=round(cost, 8),
                latency_ms=0,
            )
            cost_logger.info(
                "nebius_usage purpose=%s calls=%d prompt_tokens=%d completion_tokens=%d "
                "total_tokens=%d estimated_usd=%.6f budget_usd=%.2f",
                purpose,
                self.calls,
                self.prompt_tokens,
                self.completion_tokens,
                self.prompt_tokens + self.completion_tokens,
                self.spent_usd,
                settings.model_budget_usd,
            )
        self._append(usage)
        return usage

    def _append(self, usage: Usage) -> None:
        try:
            path = Path("logs") / "usage.jsonl"
            path.parent.mkdir(exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(asdict(usage), ensure_ascii=False) + "\n")
        except OSError:
            pass

    def budget_ok(self) -> bool:
        with self._lock:
            return self.spent_usd < get_settings().model_budget_usd

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "calls": self.calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.prompt_tokens + self.completion_tokens,
                "estimated_usd": round(self.spent_usd, 6),
            }

    def reset(self) -> None:
        with self._lock:
            self.prompt_tokens = 0
            self.completion_tokens = 0
            self.calls = 0
            self.spent_usd = 0.0


cost_tracker = CostTracker()


def prompt_text(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8").strip()


class NebiusClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: OpenAI | None = None

    @property
    def configured(self) -> bool:
        return self.settings.model_configured

    def _client_or_create(self) -> OpenAI:
        if not self.configured:
            raise ModelError("Nebius is not configured", retryable=False)
        if self._client is None:
            self._client = OpenAI(
                base_url=self.settings.nebius_base_url,
                api_key=self.settings.nebius_api_key,
                timeout=self.settings.model_timeout_seconds,
                max_retries=0,
            )
        return self._client

    def json_chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        purpose: str,
        max_tokens: int | None = None,
        retries: int = 1,
    ) -> dict[str, Any]:
        """One JSON-mode call with at most one retry for timeout/5xx/bad JSON."""
        if not cost_tracker.budget_ok():
            raise BudgetExceeded()
        max_tokens = max_tokens or self.settings.model_max_tokens
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            started = time.perf_counter()
            try:
                response = self._client_or_create().chat.completions.create(
                    model=self.settings.nebius_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=self.settings.model_temperature,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                )
                latency_ms = int((time.perf_counter() - started) * 1000)
                usage = response.usage
                if usage is not None:
                    cost_tracker.record(
                        purpose,
                        int(usage.prompt_tokens or 0),
                        int(usage.completion_tokens or 0),
                    )
                content = (response.choices[0].message.content or "").strip()
                parsed = _parse_json_object(content)
                logger.info(
                    "model_call purpose=%s attempt=%d latency_ms=%d parsed=ok",
                    purpose,
                    attempt + 1,
                    latency_ms,
                )
                return parsed
            except (APITimeoutError, APIConnectionError, RateLimitError, APIStatusError) as exc:
                retryable = not isinstance(exc, BadRequestError)
                if isinstance(exc, AuthenticationError):
                    retryable = False
                status = getattr(exc, "status_code", None)
                if status is not None and 400 <= int(status) < 500 and int(status) != 429:
                    retryable = False
                last_error = ModelError(f"model transport error: {type(exc).__name__}", retryable)
                logger.warning(
                    "model_call_failed purpose=%s attempt=%d error=%s retryable=%s",
                    purpose,
                    attempt + 1,
                    type(exc).__name__,
                    retryable,
                )
            except ModelOutputError as exc:
                last_error = exc
                logger.warning(
                    "model_json_invalid purpose=%s attempt=%d error=%s",
                    purpose,
                    attempt + 1,
                    type(exc).__name__,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = ModelError(f"model error: {type(exc).__name__}", retryable=False)
                logger.warning(
                    "model_call_failed purpose=%s attempt=%d error=%s",
                    purpose,
                    attempt + 1,
                    type(exc).__name__,
                )
                break
            if attempt < retries and isinstance(last_error, ModelError) and last_error.retryable:
                continue
            break
        if isinstance(last_error, ModelError):
            raise last_error
        raise ModelError("model call failed")


def _parse_json_object(content: str) -> dict[str, Any]:
    if not content:
        raise ModelOutputError("model returned empty content")
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].lstrip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ModelOutputError("model did not return a JSON object") from None
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ModelOutputError("model returned invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ModelOutputError("model JSON is not an object")
    return parsed


nebius = NebiusClient()
