from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal, cast

from fastmcp import FastMCP

from llm_chat_mcp.config import load_config
from llm_chat_mcp.dialects import DialectRegistry, default_dialect_registry
from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.providers import ProviderRegistry
from llm_chat_mcp.sessions import MemoryThreadStore, ThreadStore
from llm_chat_mcp.tools import LlmChatService


def create_server(
    config_path: str | Path | None = None,
    *,
    dialects: DialectRegistry | None = None,
    threads: ThreadStore | None = None,
    validate_environment: bool = True,
) -> FastMCP:
    config = load_config(config_path)
    providers = ProviderRegistry(config)
    if validate_environment:
        providers.validate_environment()

    service = LlmChatService(
        providers=providers,
        dialects=dialects or default_dialect_registry(),
        threads=threads or MemoryThreadStore(),
    )
    mcp = FastMCP("llm-chat-mcp")
    model_annotation = _model_literal(providers.allowed_model_refs())

    async def llm_chat(
        model: str,
        prompt: str,
        thread_id: str | None = None,
    ) -> dict[str, object]:
        """Call a configured LLM chat backend."""
        try:
            output = await service.chat(model=model, prompt=prompt, thread_id=thread_id)
        except GatewayError as exc:
            raise ValueError(exc.to_payload().model_dump(exclude_none=True)) from exc
        return output.model_dump(exclude_none=True)

    llm_chat.__annotations__["model"] = model_annotation
    mcp.tool(name="llm_chat")(llm_chat)
    return mcp


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the llm-chat-mcp server.")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to llm-chat-mcp TOML config.",
    )
    args = parser.parse_args(argv)
    create_server(args.config).run()


def _model_literal(model_refs: list[str]) -> object:
    if not model_refs:
        return str
    return cast(Any, Literal).__getitem__(tuple(model_refs))
