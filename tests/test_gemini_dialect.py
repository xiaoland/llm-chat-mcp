from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, cast

from llm_chat_mcp.config import load_config
from llm_chat_mcp.dialects.gemini_generate_content import GeminiGenerateContentDialect
from llm_chat_mcp.providers import ProviderRegistry
from llm_chat_mcp.schemas.chat import ChatMessage, ChatRequest


@dataclass
class RecordedCall:
    model: str
    contents: list[dict]
    config: object


class FakeModels:
    def __init__(self) -> None:
        self.call: RecordedCall | None = None

    async def generate_content(self, *, model: str, contents: list[dict], config: object):
        self.call = RecordedCall(model=model, contents=contents, config=config)
        return SimpleNamespace(
            text="gemini reply",
            usage_metadata=SimpleNamespace(
                prompt_token_count=10,
                candidates_token_count=5,
                total_token_count=15,
            ),
            candidates=[SimpleNamespace(finish_reason="STOP")],
            response_id="response-1",
        )


class FakeAio:
    def __init__(self) -> None:
        self.models = FakeModels()


class FakeClient:
    def __init__(self) -> None:
        self.aio = FakeAio()


async def test_gemini_dialect_maps_messages_and_usage(config_file):
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)
    provider = registry.get_provider("gemini")
    model_ref = registry.resolve("gemini:gemini-flash")
    fake_client = FakeClient()
    dialect = GeminiGenerateContentDialect(client_factory=lambda _provider: fake_client)

    response = await dialect.chat(
        provider,
        ChatRequest(
            model_ref=model_ref,
            messages=[
                ChatMessage.text("user", "hello"),
                ChatMessage.text("assistant", "hi"),
                ChatMessage.text("user", "again"),
            ],
            max_output_tokens=123,
            request_id="req_test",
        ),
    )

    call = fake_client.aio.models.call
    assert call is not None
    assert call.model == "gemini-3-flash-preview"
    assert call.contents == [
        {"role": "user", "parts": [{"text": "hello"}]},
        {"role": "model", "parts": [{"text": "hi"}]},
        {"role": "user", "parts": [{"text": "again"}]},
    ]
    config = cast(Any, call.config)
    assert config.max_output_tokens == 123
    assert response.message.text_content() == "gemini reply"
    assert response.usage is not None
    assert response.usage.input_tokens == 10
    assert response.response_id == "response-1"
