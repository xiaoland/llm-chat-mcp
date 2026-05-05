from __future__ import annotations

from typing import Protocol

from llm_chat_mcp.schemas.chat import ChatMessage


class ThreadStore(Protocol):
    async def create(self) -> str:
        ...

    async def get(self, thread_id: str) -> list[ChatMessage]:
        ...

    async def append(self, thread_id: str, messages: list[ChatMessage]) -> None:
        ...

    async def clear(self, thread_id: str) -> None:
        ...
