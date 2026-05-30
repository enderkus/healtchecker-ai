"""Configuration models and loaders.

Configuration sources (in increasing order of precedence):
  1. In-code defaults
  2. Environment variables / .env (HC_ prefix, nested delimiter "__") - mostly secrets
  3. config/config.yaml file
  4. CLI flags (applied in the command layer)
"""

from __future__ import annotations

import os
from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TargetMode(str, Enum):
    LOCAL = "local"
    SSH = "ssh"


class KnownHostsPolicy(str, Enum):
    REJECT = "reject"
    AUTO_ADD = "auto_add"


class LLMConfig(BaseModel):
    """Local LLM (OpenAI-compatible) connection settings."""

    base_url: str = "http://192.168.1.47:1234/v1"
    api_key: str = "lm-studio"
    model_id: str = "qwen/qwen3.6-35b-a3b"
    temperature: float = 0.2
    max_tokens: int = 4096
    request_timeout: int = 900


class TargetConfig(BaseModel):
    """A single assessment target (local or remote SSH)."""

    mode: TargetMode = TargetMode.LOCAL
    host: str | None = None
    port: int = 22
    username: str | None = None
    password: str | None = None
    key_filename: str | None = None
    sudo: bool = False
    sudo_password: str | None = None
    known_hosts_policy: KnownHostsPolicy = KnownHostsPolicy.REJECT

    @model_validator(mode="after")
    def _validate(self) -> "TargetConfig":
        if self.mode == TargetMode.SSH and not self.host:
            raise ValueError("'host' is required for an SSH target.")
        return self

    def expanded_key_filename(self) -> str | None:
        if self.key_filename:
            return os.path.expanduser(self.key_filename)
        return None


class AppConfig(BaseSettings):
    """Application-wide configuration."""

    model_config = SettingsConfigDict(
        env_prefix="HC_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
    )

    llm: LLMConfig = Field(default_factory=LLMConfig)
    output_dir: str = "./reports"
    collectors: list[str] = Field(default_factory=list)
    # Default languages to additionally translate the report into (e.g. ["tr"]).
    translate_to: list[str] = Field(default_factory=list)
    targets: dict[str, TargetConfig] = Field(
        default_factory=lambda: {"local": TargetConfig(mode=TargetMode.LOCAL)}
    )

    @classmethod
    def load(cls, config_path: str | Path | None = None) -> "AppConfig":
        """Load configuration by merging the YAML file (if present) with env vars."""
        file_data: dict[str, Any] = {}
        path = Path(config_path) if config_path else Path("config/config.yaml")
        if path.exists():
            with open(path, "r", encoding="utf-8") as fh:
                file_data = yaml.safe_load(fh) or {}

        # Load env vars via BaseSettings, then layer the file data on top.
        env_cfg = cls()
        merged = _deep_merge(env_cfg.model_dump(), file_data)
        return cls(**merged)

    def get_target(self, name: str) -> TargetConfig:
        if name not in self.targets:
            available = ", ".join(self.targets) or "(none)"
            raise KeyError(f"Target '{name}' not found. Defined targets: {available}")
        return self.targets[name]


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge override onto base (override wins)."""
    result = dict(base)
    for key, value in override.items():
        if value is None:
            continue
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
