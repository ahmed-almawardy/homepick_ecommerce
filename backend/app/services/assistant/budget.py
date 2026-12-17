"""Daily Workers AI usage counter, so the assistant stays inside the free allowance.

Cloudflare resets the free 10,000 neurons at 00:00 UTC, so the counter is per UTC day.
"""

from datetime import UTC, datetime
from typing import Any

from redis.exceptions import RedisError

from app.core.config import get_settings


def _key(now: datetime | None = None) -> str:
    return f"assistant:neurons:{(now or datetime.now(UTC)).strftime('%Y%m%d')}"


async def neurons_used_today(redis: Any) -> float:
    try:
        value = await redis.get(_key())
    except RedisError:
        return 0.0
    return float(value or 0)


async def budget_left(redis: Any) -> float:
    return get_settings().assistant_daily_neuron_budget - await neurons_used_today(redis)


async def record(redis: Any, neurons: float) -> None:
    if neurons <= 0:
        return
    key = _key()
    try:
        await redis.incrbyfloat(key, round(neurons, 3))
        await redis.expire(key, 60 * 60 * 48)
    except RedisError:
        pass


def chat_neurons(prompt_tokens: int, completion_tokens: int) -> float:
    s = get_settings()
    return (prompt_tokens * s.assistant_neurons_per_m_input + completion_tokens * s.assistant_neurons_per_m_output) / 1_000_000


def speech_neurons(seconds: float) -> float:
    return max(seconds, 1.0) / 60 * get_settings().assistant_stt_neurons_per_minute
