from __future__ import annotations

from uuid import uuid4

from llm_chat_mcp.dialects import DialectRegistry
from llm_chat_mcp.providers import ProviderRegistry
from llm_chat_mcp.schemas.chat import ChatMessage, ChatRequest, LlmChatOutput
from llm_chat_mcp.sessions import ThreadStore


class LlmChatService:
    def __init__(
        self,
        providers: ProviderRegistry,
        dialects: DialectRegistry,
        threads: ThreadStore,
    ) -> None:
        self._providers = providers
        self._dialects = dialects
        self._threads = threads

    async def chat(
        self,
        *,
        model: str,
        prompt: str,
        thread_id: str | None = None,
    ) -> LlmChatOutput:
        request_id = f"req_{uuid4().hex}"
        model_ref = self._providers.resolve(model)
        provider = self._providers.get_provider(model_ref.provider_id)
        dialect = self._dialects.get(model_ref.dialect)

        active_thread_id = await self._resolve_thread_id(thread_id)
        messages = await self._load_thread_messages(active_thread_id)
        user_message = ChatMessage.text("user", prompt)
        messages.append(user_message)

        max_output_tokens = (
            model_ref.max_output_tokens
            or self._providers.config.server.default_max_output_tokens
        )
        request = ChatRequest(
            model_ref=model_ref,
            messages=messages,
            max_output_tokens=max_output_tokens,
            request_id=request_id,
        )
        response = await dialect.chat(provider, request)

        if active_thread_id is not None:
            await self._threads.append(active_thread_id, [user_message, response.message])

        return LlmChatOutput(
            model=model_ref.ref,
            message=response.message.text_content(),
            thread_id=active_thread_id,
            usage=response.usage,
            finish_reason=response.finish_reason,
            request_id=request_id,
            response_id=response.response_id,
        )

    async def _resolve_thread_id(self, thread_id: str | None) -> str | None:
        if thread_id is None:
            return None
        if thread_id == "new":
            return await self._threads.create()
        return thread_id

    async def _load_thread_messages(self, thread_id: str | None) -> list[ChatMessage]:
        if thread_id is None:
            return []
        return await self._threads.get(thread_id)
