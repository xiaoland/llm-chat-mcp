from __future__ import annotations

import pytest

from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.schemas.chat import ChatMessage
from llm_chat_mcp.sessions import MemoryThreadStore


async def test_memory_thread_store_append_and_get():
    store = MemoryThreadStore()
    thread_id = await store.create()

    await store.append(thread_id, [ChatMessage.text("user", "hello")])
    messages = await store.get(thread_id)

    assert messages[0].role == "user"
    assert messages[0].text_content() == "hello"


async def test_memory_thread_store_returns_copy():
    store = MemoryThreadStore()
    thread_id = await store.create()
    await store.append(thread_id, [ChatMessage.text("user", "hello")])

    messages = await store.get(thread_id)
    messages.append(ChatMessage.text("assistant", "changed"))

    assert len(await store.get(thread_id)) == 1


async def test_memory_thread_store_unknown_thread():
    store = MemoryThreadStore()

    with pytest.raises(GatewayError) as exc_info:
        await store.get("missing")

    assert exc_info.value.code == "thread_not_found"
