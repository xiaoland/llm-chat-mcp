from __future__ import annotations

from typing import Protocol

from llm_chat_mcp.schemas.chat import ChatRequest, ChatResponse
from llm_chat_mcp.schemas.config import ProviderConfig


class ChatDialect(Protocol):
    async def chat(self, provider: ProviderConfig, request: ChatRequest) -> ChatResponse:
        ...
