from __future__ import annotations

from copy import deepcopy
from uuid import uuid4

from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.schemas.chat import ChatMessage


class MemoryThreadStore:
    def __init__(self) -> None:
        self._threads: dict[str, list[ChatMessage]] = {}

    async def create(self) -> str:
        thread_id = f"thread_{uuid4().hex}"
        self._threads[thread_id] = []
        return thread_id

    async def get(self, thread_id: str) -> list[ChatMessage]:
        if thread_id not in self._threads:
            raise GatewayError(
                code="thread_not_found",
                message=f"thread not found: {thread_id}",
            )
        return deepcopy(self._threads[thread_id])

    async def append(self, thread_id: str, messages: list[ChatMessage]) -> None:
        if thread_id not in self._threads:
            raise GatewayError(
                code="thread_not_found",
                message=f"thread not found: {thread_id}",
            )
        self._threads[thread_id].extend(deepcopy(messages))

    async def clear(self, thread_id: str) -> None:
        if thread_id not in self._threads:
            raise GatewayError(
                code="thread_not_found",
                message=f"thread not found: {thread_id}",
            )
        self._threads[thread_id] = []
