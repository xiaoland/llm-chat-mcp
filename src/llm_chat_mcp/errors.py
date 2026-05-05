from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel


class GatewayErrorPayload(BaseModel):
    code: str
    message: str
    provider_id: str | None = None
    model: str | None = None
    request_id: str | None = None
    retryable: bool = False


@dataclass(slots=True)
class GatewayError(Exception):
    code: str
    message: str
    provider_id: str | None = None
    model: str | None = None
    request_id: str | None = None
    retryable: bool = False

    def to_payload(self) -> GatewayErrorPayload:
        return GatewayErrorPayload(
            code=self.code,
            message=self.message,
            provider_id=self.provider_id,
            model=self.model,
            request_id=self.request_id,
            retryable=self.retryable,
        )

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"
