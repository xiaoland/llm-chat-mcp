from __future__ import annotations

from llm_chat_mcp.dialects.base import ChatDialect
from llm_chat_mcp.dialects.gemini_generate_content import GeminiGenerateContentDialect
from llm_chat_mcp.errors import GatewayError


class DialectRegistry:
    def __init__(self, dialects: dict[str, ChatDialect] | None = None) -> None:
        self._dialects = dialects or {}

    def register(self, name: str, dialect: ChatDialect) -> None:
        self._dialects[name] = dialect

    def get(self, name: str) -> ChatDialect:
        dialect = self._dialects.get(name)
        if dialect is None:
            raise GatewayError(
                code="provider_error",
                message=f"dialect is not registered: {name}",
            )
        return dialect


def default_dialect_registry() -> DialectRegistry:
    return DialectRegistry(
        {
            "gemini_generate_content": GeminiGenerateContentDialect(),
        }
    )
