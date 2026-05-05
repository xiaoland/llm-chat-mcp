from __future__ import annotations

import pytest

from llm_chat_mcp.config import load_config
from llm_chat_mcp.errors import GatewayError
from llm_chat_mcp.providers import ProviderRegistry, parse_model_ref


def test_parse_model_ref_accepts_variant():
    parsed = parse_model_ref("openai-main:main-reasoning:high")

    assert parsed.provider_id == "openai-main"
    assert parsed.model_id == "main-reasoning"
    assert parsed.variant == "high"


def test_parse_model_ref_rejects_bad_shape():
    with pytest.raises(GatewayError) as exc_info:
        parse_model_ref("gemini")

    assert exc_info.value.code == "invalid_model_ref"


def test_resolve_model_ref(config_file, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai")
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)

    resolved = registry.resolve("openai-main:main-reasoning:high")

    assert resolved.provider_id == "openai-main"
    assert resolved.provider_model == "gpt-example"
    assert resolved.variant == "high"
    assert resolved.dialect == "openai_responses"


def test_resolve_model_ref_rejects_unknown_variant(config_file):
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)

    with pytest.raises(GatewayError) as exc_info:
        registry.resolve("openai-main:main-reasoning:extreme")

    assert exc_info.value.code == "invalid_model_ref"


def test_validate_environment_ignores_disabled_provider(config_file, monkeypatch):
    monkeypatch.delenv("MISSING_DISABLED_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai")
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)

    registry.validate_environment()


def test_validate_environment_fails_for_enabled_missing_key(config_file, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)

    with pytest.raises(GatewayError) as exc_info:
        registry.validate_environment()

    assert exc_info.value.code == "missing_api_key"
