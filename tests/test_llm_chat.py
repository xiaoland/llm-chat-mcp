from __future__ import annotations

from dataclasses import dataclass, field

from llm_chat_mcp.config import load_config
from llm_chat_mcp.dialects import DialectRegistry
from llm_chat_mcp.dialects.base import ChatDialect
from llm_chat_mcp.providers import ProviderRegistry
from llm_chat_mcp.schemas.chat import ChatMessage, ChatRequest, ChatResponse, TokenUsage
from llm_chat_mcp.sessions import MemoryThreadStore
from llm_chat_mcp.tools import LlmChatService


@dataclass
class RecordingDialect(ChatDialect):
    requests: list[ChatRequest] = field(default_factory=list)

    async def chat(self, _provider, request: ChatRequest) -> ChatResponse:
        self.requests.append(request)
        return ChatResponse(
            message=ChatMessage.text("assistant", f"reply {len(request.messages)}"),
            usage=TokenUsage(input_tokens=1, output_tokens=2, total_tokens=3),
            finish_reason="STOP",
            response_id="provider-response",
        )


async def test_llm_chat_stateless(config_file):
    config = load_config(config_file, load_env=False)
    dialect = RecordingDialect()
    service = LlmChatService(
        ProviderRegistry(config),
        DialectRegistry({"gemini_generate_content": dialect}),
        MemoryThreadStore(),
    )

    output = await service.chat(model="gemini:gemini-flash", prompt="hello")

    assert output.message == "reply 1"
    assert output.thread_id is None
    assert output.response_id == "provider-response"
    assert dialect.requests[0].messages[0].text_content() == "hello"


async def test_llm_chat_new_thread_and_followup(config_file):
    config = load_config(config_file, load_env=False)
    dialect = RecordingDialect()
    store = MemoryThreadStore()
    service = LlmChatService(
        ProviderRegistry(config),
        DialectRegistry({"gemini_generate_content": dialect}),
        store,
    )

    first = await service.chat(model="gemini:gemini-flash", prompt="hello", thread_id="new")
    second = await service.chat(
        model="gemini:gemini-flash",
        prompt="again",
        thread_id=first.thread_id,
    )

    assert first.thread_id is not None
    assert second.thread_id == first.thread_id
    assert len(dialect.requests[0].messages) == 1
    assert len(dialect.requests[1].messages) == 3
    assert dialect.requests[1].messages[-1].text_content() == "again"
