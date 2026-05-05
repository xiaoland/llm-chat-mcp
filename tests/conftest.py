from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    path = tmp_path / "llm-chat-mcp.toml"
    path.write_text(
        """
[server]
default_timeout_seconds = 120
default_max_output_tokens = 4096

[providers.gemini]
enabled = true
dialect = "gemini_generate_content"
base_url = "https://generativelanguage.googleapis.com"
api_key_env = "GEMINI_API_KEY"
timeout_seconds = 120

[[providers.gemini.models]]
id = "gemini-flash"
provider_model = "gemini-3-flash-preview"
max_output_tokens = 8192
variants = []

[providers.disabled]
enabled = false
dialect = "gemini_generate_content"
base_url = "https://generativelanguage.googleapis.com"
api_key_env = "MISSING_DISABLED_KEY"

[[providers.disabled.models]]
id = "off"
provider_model = "gemini-3-flash-preview"
variants = []

[providers.openai-main]
enabled = true
dialect = "openai_responses"
base_url = "https://api.openai.com/v1"
api_key_env = "OPENAI_API_KEY"

[[providers.openai-main.models]]
id = "main-reasoning"
provider_model = "gpt-example"
variants = ["low", "medium", "high"]
default_variant = "medium"
""".strip(),
        encoding="utf-8",
    )
    return path
