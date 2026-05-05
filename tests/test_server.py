from __future__ import annotations

import pytest

from llm_chat_mcp.server import create_server


async def test_server_registers_one_llm_chat_tool_with_model_enum(config_file):
    server = create_server(config_file, validate_environment=False)
    tools = await server.list_tools()

    assert [tool.name for tool in tools] == ["llm_chat"]
    schema = tools[0].parameters
    assert schema["properties"]["model"]["enum"] == [
        "gemini:gemini-flash",
        "openai-main:main-reasoning:low",
        "openai-main:main-reasoning:medium",
        "openai-main:main-reasoning:high",
    ]
    assert set(schema["properties"]) == {"model", "prompt", "thread_id"}


async def test_server_call_tool_returns_normalized_error_from_handler(config_file):
    server = create_server(config_file, validate_environment=False)

    with pytest.raises(Exception) as exc_info:
        await server.call_tool(
            "llm_chat",
            {"model": "openai-main:main-reasoning:medium", "prompt": "hello"},
        )

    assert "provider_error" in str(exc_info.value)
    assert "openai_responses" in str(exc_info.value)
