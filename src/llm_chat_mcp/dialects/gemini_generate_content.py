from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.schemas.chat import ChatMessage, ChatRequest, ChatResponse, TokenUsage
from llm_chat_mcp.schemas.config import ProviderConfig

DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com"


class GeminiGenerateContentDialect:
    def __init__(self, client_factory: Callable[[ProviderConfig], Any] | None = None) -> None:
        self._client_factory = client_factory or self._create_client

    async def chat(self, provider: ProviderConfig, request: ChatRequest) -> ChatResponse:
        client = self._client_factory(provider)
        try:
            response = await client.aio.models.generate_content(
                model=request.model_ref.provider_model,
                contents=self._to_gemini_contents(request.messages),
                config=self._to_generation_config(request),
            )
        except genai_errors.APIError as exc:
            raise self._to_gateway_error(exc, provider, request) from exc
        except TimeoutError as exc:
            raise GatewayError(
                code="provider_timeout",
                message="Gemini request timed out",
                provider_id=provider.id,
                model=request.model_ref.ref,
                request_id=request.request_id,
                retryable=True,
            ) from exc

        return ChatResponse(
            message=ChatMessage.text("assistant", getattr(response, "text", "") or ""),
            usage=self._to_usage(response),
            finish_reason=self._finish_reason(response),
            response_id=self._response_id(response),
        )

    def _create_client(self, provider: ProviderConfig) -> genai.Client:
        api_key = os.getenv(provider.api_key_env)
        if not api_key:
            raise GatewayError(
                code="missing_api_key",
                message=f"missing API key environment variable: {provider.api_key_env}",
                provider_id=provider.id,
            )

        headers = dict(provider.extra_headers)
        base_url = provider.base_url_string
        http_options: types.HttpOptions | None = None
        if base_url != DEFAULT_GEMINI_BASE_URL:
            http_options = types.HttpOptions(base_url=base_url)
        if headers:
            http_options = http_options or types.HttpOptions()
            http_options.headers = headers

        if http_options:
            return genai.Client(api_key=api_key, http_options=http_options)
        return genai.Client(api_key=api_key)

    def _to_generation_config(self, request: ChatRequest) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(max_output_tokens=request.max_output_tokens)

    def _to_gemini_contents(self, messages: list[ChatMessage]) -> list[dict[str, Any]]:
        contents: list[dict[str, Any]] = []
        for message in messages:
            role = "model" if message.role == "assistant" else "user"
            contents.append(
                {
                    "role": role,
                    "parts": [{"text": part.text} for part in message.content],
                }
            )
        return contents

    def _to_usage(self, response: Any) -> TokenUsage | None:
        usage = getattr(response, "usage_metadata", None)
        if usage is None:
            return None

        input_tokens = getattr(usage, "prompt_token_count", None)
        output_tokens = getattr(usage, "candidates_token_count", None)
        total_tokens = getattr(usage, "total_token_count", None)
        return TokenUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )

    def _finish_reason(self, response: Any) -> str | None:
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            return None
        return str(getattr(candidates[0], "finish_reason", "") or "") or None

    def _response_id(self, response: Any) -> str | None:
        for attr in ("response_id", "id", "model_version"):
            value = getattr(response, attr, None)
            if value:
                return str(value)
        return None

    def _to_gateway_error(
        self,
        exc: genai_errors.APIError,
        provider: ProviderConfig,
        request: ChatRequest,
    ) -> GatewayError:
        code = getattr(exc, "code", None)
        if code == 401 or code == 403:
            error_code = "provider_auth_failed"
            retryable = False
        elif code == 429:
            error_code = "provider_rate_limited"
            retryable = True
        elif code in {408, 504}:
            error_code = "provider_timeout"
            retryable = True
        else:
            error_code = "provider_error"
            retryable = bool(code and code >= 500)

        message = getattr(exc, "message", None) or str(exc)
        return GatewayError(
            code=error_code,
            message=message,
            provider_id=provider.id,
            model=request.model_ref.ref,
            request_id=request.request_id,
            retryable=retryable,
        )
