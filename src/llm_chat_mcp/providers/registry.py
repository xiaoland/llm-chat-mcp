from __future__ import annotations

import os

from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.providers.refs import ResolvedModelRef, parse_model_ref
from llm_chat_mcp.schemas.config import AppConfig, ModelConfig, ProviderConfig


class ProviderRegistry:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def enabled_providers(self) -> dict[str, ProviderConfig]:
        return {
            provider_id: provider
            for provider_id, provider in self.config.providers.items()
            if provider.enabled
        }

    def allowed_model_refs(self) -> list[str]:
        refs: list[str] = []
        for provider_id, provider in self.enabled_providers().items():
            for model in provider.models:
                if model.variants:
                    refs.extend(
                        f"{provider_id}:{model.id}:{variant}" for variant in model.variants
                    )
                else:
                    refs.append(f"{provider_id}:{model.id}")
        return refs

    def model_schema(self) -> dict[str, object]:
        return {
            "type": "string",
            "enum": self.allowed_model_refs(),
            "description": "Configured model reference: provider-id:model-id[:variant].",
        }

    def validate_environment(self) -> None:
        for provider in self.enabled_providers().values():
            if not os.getenv(provider.api_key_env):
                raise GatewayError(
                    code="missing_api_key",
                    message=f"missing API key environment variable: {provider.api_key_env}",
                    provider_id=provider.id,
                )

    def get_provider(self, provider_id: str) -> ProviderConfig:
        provider = self.config.providers.get(provider_id)
        if provider is None:
            raise GatewayError(
                code="invalid_model_ref",
                message=f"unknown provider: {provider_id}",
                provider_id=provider_id,
            )
        if not provider.enabled:
            raise GatewayError(
                code="provider_disabled",
                message=f"provider is disabled: {provider_id}",
                provider_id=provider_id,
            )
        return provider

    def resolve(self, model_ref: str) -> ResolvedModelRef:
        parsed = parse_model_ref(model_ref)
        provider = self.get_provider(parsed.provider_id)
        model = self._find_model(provider, parsed.model_id, model_ref)

        if parsed.variant is not None and parsed.variant not in model.variants:
            raise GatewayError(
                code="invalid_model_ref",
                message=f"variant is not configured for model: {parsed.variant}",
                provider_id=provider.id,
                model=model_ref,
            )
        if parsed.variant is None and model.variants:
            if model.default_variant is None:
                raise GatewayError(
                    code="invalid_model_ref",
                    message="model requires a configured variant",
                    provider_id=provider.id,
                    model=model_ref,
                )
            resolved_ref = f"{provider.id}:{model.id}:{model.default_variant}"
            variant = model.default_variant
        else:
            resolved_ref = model_ref
            variant = parsed.variant

        return ResolvedModelRef(
            ref=resolved_ref,
            provider_id=provider.id,
            model_id=model.id,
            provider_model=model.native_model,
            variant=variant,
            dialect=provider.dialect,
            max_output_tokens=model.max_output_tokens,
        )

    def _find_model(
        self,
        provider: ProviderConfig,
        model_id: str,
        model_ref: str,
    ) -> ModelConfig:
        for model in provider.models:
            if model.id == model_id:
                return model
        raise GatewayError(
            code="invalid_model_ref",
            message=f"unknown model for provider {provider.id}: {model_id}",
            provider_id=provider.id,
            model=model_ref,
        )
