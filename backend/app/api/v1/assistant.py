"""AI shopping assistant API. Shown only when the admin turns on the "ai_assistant" feature."""

import base64
import binascii
import json
import re
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_optional_user, get_redis
from app.core.config import get_settings
from app.db.session import get_db
from app.models import User
from app.schemas.products import CreateOrderRequest, OrderLineIn
from app.services.assistant import budget
from app.services.assistant.agent import (BudgetExhausted, load_conversation, note_in_conversation, owner_key,
                                          run_turn, save_conversation)
from app.services.assistant.cloudflare import AssistantUnavailable, transcribe
from app.services.assistant.tools import ToolContext
from app.services.features import AI_ASSISTANT, is_enabled
from app.services.orders import add_items_to_order, place_order

router = APIRouter(prefix="/assistant", tags=["AI assistant"])

MAX_IMAGE_BYTES = 2 * 1024 * 1024
MAX_AUDIO_BYTES = 3 * 1024 * 1024
IMAGE_DATA_URL = re.compile(r"^data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=\s]+)$")
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/aac"}

BUSY_MESSAGES = {
    "en": "The assistant has helped a lot of customers today and is resting until tomorrow. You can still browse and order as usual.",
    "ar": "ساعد المساعد عدداً كبيراً من العملاء اليوم وسيعود غداً. يمكنك التصفح والطلب كالمعتاد.",
}


async def assistant_enabled(db: AsyncSession = Depends(get_db)) -> None:
    if not await is_enabled(db, AI_ASSISTANT):
        raise HTTPException(status_code=404, detail="The assistant is not available")
    if not get_settings().assistant_configured:
        raise HTTPException(status_code=503, detail="The assistant is not set up yet")


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def rate_limit(redis: Any, who: str) -> None:
    window = int(datetime.now(UTC).timestamp() // 600)
    key = f"assistant:rl:{who}:{window}"
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, 660)
    except RedisError:
        return
    if count > get_settings().assistant_messages_per_10_minutes:
        raise HTTPException(status_code=429, detail="Too many messages. Please wait a few minutes.")


class ChatRequest(BaseModel):
    conversation_id: str | None = Field(default=None, max_length=64)
    message: str = Field(default="", max_length=2000)
    image: str | None = Field(default=None, description="A photo as a data URL (JPEG, PNG or WebP, up to 2 MB).")
    locale: Literal["en", "ar"] = "en"
    mode: Literal["text", "voice"] = "text"


def validate_image(data_url: str | None) -> str | None:
    if not data_url:
        return None
    match = IMAGE_DATA_URL.match(data_url.strip())
    if not match:
        raise HTTPException(status_code=422, detail="Send the photo as a JPEG, PNG or WebP image")
    try:
        size = len(base64.b64decode(match.group(2), validate=False))
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=422, detail="The photo could not be read") from None
    if size > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="The photo is too large (2 MB maximum)")
    return re.sub(r"\s", "", data_url.strip())


@router.post("/chat", dependencies=[Depends(assistant_enabled)])
async def assistant_chat(
    payload: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
    user: User | None = Depends(get_optional_user),
):
    if not payload.message.strip() and not payload.image:
        raise HTTPException(status_code=422, detail="Type a message, send a voice note or add a photo")
    image = validate_image(payload.image)
    owner = owner_key(str(user.id) if user else None, client_ip(request))
    await rate_limit(redis, owner)
    conversation_id, history = await load_conversation(redis, payload.conversation_id, owner)
    ctx = ToolContext(db=db, redis=redis, user=user, conversation_id=conversation_id)
    try:
        reply, history = await run_turn(ctx, history, payload.message.strip(), image,
                                        locale=payload.locale, voice=payload.mode == "voice")
    except BudgetExhausted:
        return {"conversation_id": conversation_id, "reply": BUSY_MESSAGES[payload.locale], "cards": [],
                "action": None, "login_required": False, "unavailable": True}
    except AssistantUnavailable as exc:
        raise HTTPException(status_code=503, detail="The assistant is temporarily unavailable. Please try again shortly.") from exc
    await save_conversation(redis, conversation_id, owner, history)
    return {"conversation_id": conversation_id, "reply": reply, "cards": ctx.cards, "action": ctx.action,
            "login_required": ctx.login_required}


@router.post("/transcribe", dependencies=[Depends(assistant_enabled)])
async def assistant_transcribe(
    request: Request,
    audio: UploadFile = File(...),
    redis: Any = Depends(get_redis),
    user: User | None = Depends(get_optional_user),
):
    content_type = (audio.content_type or "").split(";")[0].strip().lower()
    if content_type not in AUDIO_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported audio format")
    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too long (about 1 minute maximum)")
    if len(data) < 1000:
        raise HTTPException(status_code=422, detail="The recording is empty")
    await rate_limit(redis, owner_key(str(user.id) if user else None, client_ip(request)))
    if await budget.budget_left(redis) <= 0:
        raise HTTPException(status_code=429, detail=BUSY_MESSAGES["en"])
    try:
        text, seconds = await transcribe(data)
    except AssistantUnavailable as exc:
        raise HTTPException(status_code=503, detail="Voice recognition is temporarily unavailable") from exc
    await budget.record(redis, budget.speech_neurons(seconds))
    return {"text": text}


async def _take_action(redis: Any, action_id: str, user: User) -> dict[str, Any]:
    key = f"assistant:action:{action_id}"
    raw = await redis.get(key)
    if not raw:
        raise HTTPException(status_code=404, detail="This summary has expired. Ask the assistant to prepare it again.")
    action = json.loads(raw)
    if action.get("user_id") != str(user.id):
        raise HTTPException(status_code=404, detail="This summary has expired. Ask the assistant to prepare it again.")
    await redis.delete(key)  # one use only
    return action


@router.post("/actions/{action_id}/confirm", dependencies=[Depends(assistant_enabled)])
async def confirm_action(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
    user: User = Depends(get_current_user),
):
    """Run an order action the customer reviewed. Prices and stock are checked again here."""
    action = await _take_action(redis, action_id, user)
    owner = owner_key(str(user.id), "")
    if action["kind"] == "new_order":
        request = CreateOrderRequest.model_validate(action["payload"]["request"])
        result = await place_order(db, user, request, expected_total=Decimal(action["total"]))
        await note_in_conversation(redis, action["conversation_id"], owner,
                                   f"The customer confirmed and placed order {result['order_number']} "
                                   f"(total {result['total']} EGP) and was sent to the payment page.")
        return {"ok": True, "kind": "new_order", **result}
    if action["kind"] == "add_to_order":
        items = [OrderLineIn.model_validate(line) for line in action["payload"]["items"]]
        result = await add_items_to_order(db, user, action["payload"]["order_number"], items,
                                          expected_pay_now=Decimal(action["pay_now"]))
        await note_in_conversation(redis, action["conversation_id"], owner,
                                   f"The customer confirmed adding products to order {result['order_number']}; "
                                   f"amount to pay {result['pay_now']} EGP.")
        return {"ok": True, "kind": "add_to_order", **result}
    raise HTTPException(status_code=400, detail="Unknown action")


@router.post("/actions/{action_id}/cancel", dependencies=[Depends(assistant_enabled)])
async def cancel_action(action_id: str, redis: Any = Depends(get_redis), user: User = Depends(get_current_user)):
    action = await _take_action(redis, action_id, user)
    await note_in_conversation(redis, action["conversation_id"], owner_key(str(user.id), ""),
                               "The customer cancelled the summary; nothing was ordered or changed.")
    return {"ok": True}
