from __future__ import annotations

from llm_chat_mcp.config import load_config
from llm_chat_mcp.providers import ProviderRegistry


def test_config_loads_providers_and_injects_ids(config_file):
    config = load_config(config_file, load_env=False)

    assert config.providers["gemini"].id == "gemini"
    assert config.providers["gemini"].models[0].native_model == "gemini-3-flash-preview"
    assert config.providers["disabled"].enabled is False


def test_registry_model_schema_expands_enabled_models(config_file):
    config = load_config(config_file, load_env=False)
    registry = ProviderRegistry(config)

    assert registry.model_schema()["enum"] == [
        "gemini:gemini-flash",
        "openai-main:main-reasoning:low",
        "openai-main:main-reasoning:medium",
        "openai-main:main-reasoning:high",
    ]
