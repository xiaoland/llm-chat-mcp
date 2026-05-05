from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import AnyUrl, BaseModel, Field, field_validator, model_validator


class ServerConfig(BaseModel):
    default_timeout_seconds: int = Field(default=120, gt=0)
    default_max_output_tokens: int = Field(default=4096, gt=0)


class ModelConfig(BaseModel):
    id: str = Field(min_length=1)
    provider_model: str | None = None
    variants: list[str] = Field(default_factory=list)
    default_variant: str | None = None
    max_output_tokens: int | None = Field(default=None, gt=0)

    @field_validator("variants")
    @classmethod
    def validate_variants(cls, variants: list[str]) -> list[str]:
        seen: set[str] = set()
        for variant in variants:
            if not variant:
                raise ValueError("variant must be non-empty")
            if ":" in variant:
                raise ValueError("variant must not contain ':'")
            if variant in seen:
                raise ValueError(f"duplicate variant: {variant}")
            seen.add(variant)
        return variants

    @model_validator(mode="after")
    def validate_default_variant(self) -> ModelConfig:
        if self.default_variant is not None and self.default_variant not in self.variants:
            raise ValueError("default_variant must be listed in variants")
        return self

    @property
    def native_model(self) -> str:
        return self.provider_model or self.id


class ProviderConfig(BaseModel):
    id: str = Field(min_length=1)
    enabled: bool = True
    dialect: str = Field(min_length=1)
    base_url: AnyUrl
    api_key_env: str = Field(min_length=1)
    timeout_seconds: int | None = Field(default=None, gt=0)
    extra_headers: dict[str, str] = Field(default_factory=dict)
    models: list[ModelConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_model_ids(self) -> ProviderConfig:
        seen: set[str] = set()
        for model in self.models:
            if ":" in model.id:
                raise ValueError("model id must not contain ':'")
            if model.id in seen:
                raise ValueError(f"duplicate model id: {model.id}")
            seen.add(model.id)
        return self

    @property
    def base_url_string(self) -> str:
        return str(self.base_url).rstrip("/")


class AppConfig(BaseModel):
    server: ServerConfig = Field(default_factory=ServerConfig)
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def inject_provider_ids(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        providers = data.get("providers")
        if isinstance(providers, dict):
            data = dict(data)
            data["providers"] = {
                provider_id: {"id": provider_id, **provider_data}
                for provider_id, provider_data in providers.items()
                if isinstance(provider_data, dict)
            }
        return data

    @model_validator(mode="after")
    def validate_provider_ids(self) -> AppConfig:
        for provider_id, provider in self.providers.items():
            if provider.id != provider_id:
                raise ValueError("provider table key must match provider id")
            if ":" in provider_id:
                raise ValueError("provider id must not contain ':'")
        return self


def default_config_path() -> Path:
    return Path.cwd() / "llm-chat-mcp.toml"
