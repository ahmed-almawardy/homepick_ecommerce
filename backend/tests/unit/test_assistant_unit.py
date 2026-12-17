"""Assistant pieces that don't need a database."""

import base64

import pytest
from fastapi import HTTPException

from app.services.assistant import budget
from app.services.assistant.agent import SYSTEM_PROMPT, trim_history, _without_images
from app.services.assistant.cloudflare import AssistantUnavailable, parse_chat_response
from app.services.assistant.tools import TOOL_NAMES, TOOL_SCHEMAS


def test_parses_tool_calls_with_string_or_object_arguments():
    result = parse_chat_response({"choices": [{"message": {"content": None, "tool_calls": [
        {"id": "a", "function": {"name": "search_products", "arguments": '{"query": "kettle"}'}},
        {"id": "b", "function": {"name": "get_product", "arguments": {"product_slug": "x"}}},
        {"id": "c", "function": {"name": "list_offers", "arguments": "not json"}},
    ]}}], "usage": {"prompt_tokens": 100, "completion_tokens": 7}})
    assert [(c.name, c.arguments) for c in result.tool_calls] == [
        ("search_products", {"query": "kettle"}), ("get_product", {"product_slug": "x"}), ("list_offers", {})]
    assert (result.prompt_tokens, result.completion_tokens) == (100, 7)


def test_parses_workers_ai_result_wrapper_and_content_parts():
    result = parse_chat_response({"result": {"choices": [{"message": {"content": [{"type": "text", "text": "Hi "}]}}]}})
    assert result.content == "Hi" and result.tool_calls == []


def test_empty_model_answer_is_an_error():
    with pytest.raises(AssistantUnavailable):
        parse_chat_response({"choices": []})


def test_history_trimming_starts_at_a_customer_message():
    messages = []
    for i in range(20):
        messages += [{"role": "user", "content": f"q{i}"}, {"role": "assistant", "content": "", "tool_calls": [{}]},
                     {"role": "tool", "content": "{}"}, {"role": "assistant", "content": f"a{i}"}]
    trimmed = trim_history(messages)
    assert trimmed[0]["role"] == "user" and len(trimmed) <= 24 and trimmed[-1]["content"] == "a19"


def test_photos_are_not_kept_in_memory():
    message = {"role": "user", "content": [{"type": "text", "text": "this one"},
                                           {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}}]}
    assert _without_images(message) == {"role": "user", "content": "this one [The customer shared a photo]"}


def test_budget_maths_matches_cloudflare_rates():
    # 1M input tokens of gemma-4-26b = 9,091 neurons; one minute of whisper-large-v3-turbo = 46.63
    assert budget.chat_neurons(1_000_000, 0) == pytest.approx(9091)
    assert budget.chat_neurons(2000, 200) == pytest.approx(18.18 + 5.45, abs=0.01)
    assert budget.speech_neurons(60) == pytest.approx(46.63)


def test_assistant_scope_is_limited_to_store_tasks():
    assert TOOL_NAMES == {"search_products", "get_product", "list_offers", "list_my_orders", "track_order",
                          "get_saved_shipping_details", "prepare_new_order", "prepare_add_to_order"}
    write_like = [t["function"]["name"] for t in TOOL_SCHEMAS
                  if any(w in t["function"]["name"] for w in ("delete", "cancel", "refund", "update", "set_", "pay"))]
    assert write_like == []
    assert "ONLY help" in SYSTEM_PROMPT and "Never ask for card numbers" in SYSTEM_PROMPT
    assert "nothing happens until the customer taps Confirm" in SYSTEM_PROMPT


def test_photo_validation():
    from app.api.v1.assistant import validate_image

    small = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + b"0" * 100).decode()
    assert validate_image(small) == small
    assert validate_image(None) is None
    for bad in ("data:image/gif;base64,AAAA", "https://example.com/a.jpg", "data:text/html;base64,AAAA"):
        with pytest.raises(HTTPException) as error:
            validate_image(bad)
        assert error.value.status_code == 422
    huge = "data:image/png;base64," + base64.b64encode(b"0" * (2 * 1024 * 1024 + 1)).decode()
    with pytest.raises(HTTPException) as error:
        validate_image(huge)
    assert error.value.status_code == 413
