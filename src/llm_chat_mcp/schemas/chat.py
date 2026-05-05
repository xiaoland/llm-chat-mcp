from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from llm_chat_mcp.providers.refs import ResolvedModelRef


class TextPart(BaseModel):
    type: Literal["text"] = "text"
    text: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: list[TextPart]

    @classmethod
    def text(cls, role: Literal["user", "assistant"], text: str) -> ChatMessage:
        return cls(role=role, content=[TextPart(text=text)])

    def text_content(self) -> str:
        return "\n".join(part.text for part in self.content if part.type == "text")


class TokenUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class ChatRequest(BaseModel):
    model_ref: ResolvedModelRef
    messages: list[ChatMessage]
    max_output_tokens: int | None = None
    request_id: str


class ChatResponse(BaseModel):
    message: ChatMessage
    usage: TokenUsage | None = None
    finish_reason: str | None = None
    response_id: str | None = None


class LlmChatOutput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    model: str
    message: str
    thread_id: str | None = None
    usage: TokenUsage | None = None
    finish_reason: str | None = None
    request_id: str = Field(min_length=1)
    response_id: str | None = None
