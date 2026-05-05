from __future__ import annotations

from pydantic import BaseModel

from llm_chat_mcp.errors import GatewayError


class ParsedModelRef(BaseModel):
    provider_id: str
    model_id: str
    variant: str | None = None


class ResolvedModelRef(BaseModel):
    ref: str
    provider_id: str
    model_id: str
    provider_model: str
    variant: str | None = None
    dialect: str
    max_output_tokens: int | None = None


def parse_model_ref(model_ref: str) -> ParsedModelRef:
    parts = model_ref.split(":")
    if len(parts) not in {2, 3} or any(part == "" for part in parts):
        raise GatewayError(
            code="invalid_model_ref",
            message="model must use provider-id:model-id[:variant]",
            model=model_ref,
        )
    provider_id, model_id = parts[0], parts[1]
    variant = parts[2] if len(parts) == 3 else None
    return ParsedModelRef(provider_id=provider_id, model_id=model_id, variant=variant)
