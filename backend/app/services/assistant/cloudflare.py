"""Minimal Cloudflare Workers AI client (REST): chat with tools, and speech-to-text."""

import base64
import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import get_settings


class AssistantUnavailable(RuntimeError):
    """Cloudflare is not configured, unreachable, or returned an error."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatResult:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    raw_message: dict[str, Any] = field(default_factory=dict)


def _auth() -> tuple[str, dict[str, str]]:
    settings = get_settings()
    if not settings.assistant_configured:
        raise AssistantUnavailable("Cloudflare Workers AI is not configured")
    return (f"{settings.cloudflare_api_base.rstrip('/')}/{settings.cloudflare_account_id}/ai",
            {"Authorization": f"Bearer {settings.cloudflare_api_token.get_secret_value()}"})


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def parse_chat_response(payload: dict[str, Any]) -> ChatResult:
    """Read an OpenAI-style chat completion (also tolerates Workers AI's {"result": ...} wrapper)."""
    body = payload.get("result") if isinstance(payload.get("result"), dict) and "choices" in payload["result"] else payload
    choices = body.get("choices") or []
    if not choices:
        raise AssistantUnavailable("The AI model returned no answer")
    message = choices[0].get("message") or {}
    calls = []
    for index, call in enumerate(message.get("tool_calls") or []):
        function = call.get("function") or {}
        name = function.get("name") or call.get("name")
        if not name:
            continue
        calls.append(ToolCall(id=call.get("id") or f"call_{index}", name=name,
                              arguments=_parse_arguments(function.get("arguments", call.get("arguments")))))
    usage = body.get("usage") or {}
    content = message.get("content") or ""
    if isinstance(content, list):  # some models return content parts
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ChatResult(content=content.strip(), tool_calls=calls,
                      prompt_tokens=int(usage.get("prompt_tokens") or 0),
                      completion_tokens=int(usage.get("completion_tokens") or 0),
                      raw_message={"role": "assistant", "content": message.get("content") or "",
                                   **({"tool_calls": message["tool_calls"]} if message.get("tool_calls") else {})})


async def chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]], *, max_tokens: int = 700) -> ChatResult:
    base, headers = _auth()
    payload = {
        "model": get_settings().assistant_chat_model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0.3,
        "max_tokens": max_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(f"{base}/v1/chat/completions", headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise AssistantUnavailable("Cloudflare Workers AI could not be reached") from exc
    if response.status_code == 429:
        raise AssistantUnavailable("Cloudflare Workers AI daily limit reached")
    if response.is_error:
        raise AssistantUnavailable(f"Cloudflare Workers AI returned {response.status_code}")
    return parse_chat_response(response.json())


async def transcribe(audio: bytes) -> tuple[str, float]:
    """Speech to text. Returns (text, audio_seconds); the language is detected automatically."""
    base, headers = _auth()
    model = get_settings().assistant_stt_model
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(f"{base}/run/{model}", headers=headers,
                                         json={"audio": base64.b64encode(audio).decode()})
    except httpx.HTTPError as exc:
        raise AssistantUnavailable("Cloudflare Workers AI could not be reached") from exc
    if response.is_error:
        raise AssistantUnavailable(f"Speech recognition returned {response.status_code}")
    result = response.json().get("result") or {}
    info = result.get("transcription_info") or {}
    seconds = float(info.get("duration") or 0) or len(audio) / 4000  # ~32 kbit/s Opus when unknown
    return (result.get("text") or "").strip(), seconds
