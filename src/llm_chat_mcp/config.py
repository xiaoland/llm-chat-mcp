from __future__ import annotations

import os
import tomllib
from pathlib import Path

from dotenv import load_dotenv

from llm_chat_mcp.schemas.config import AppConfig, default_config_path


def load_config(path: str | Path | None = None, *, load_env: bool = True) -> AppConfig:
    if load_env:
        load_dotenv()

    config_path = (
        Path(path)
        if path is not None
        else Path(os.getenv("LLM_CHAT_MCP_CONFIG", default_config_path()))
    )
    if not config_path.exists():
        raise FileNotFoundError(f"config file not found: {config_path}")

    with config_path.open("rb") as file:
        raw = tomllib.load(file)
    return AppConfig.model_validate(raw)
