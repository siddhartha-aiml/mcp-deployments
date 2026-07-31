"""Application configuration loaded from environment variables."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the MCP agent."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenAI / LLM
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5-mini", alias="OPENAI_MODEL")
    openai_base_url: str | None = Field(default=None, alias="OPENAI_BASE_URL")
    openai_temperature: float = Field(default=0.2, alias="OPENAI_TEMPERATURE")
    openai_max_tokens: int = Field(default=4096, alias="OPENAI_MAX_TOKENS")

    # MCP server configuration
    mcp_servers_config_path: str = Field(
        default="/app/config/mcp_servers.json",
        alias="MCP_SERVERS_CONFIG_PATH",
    )
    mcp_servers_config_json: str | None = Field(
        default=None,
        alias="MCP_SERVERS_CONFIG_JSON",
    )
    mcp_client_timeout: float = Field(default=60.0, alias="MCP_CLIENT_TIMEOUT")

    # Agent behavior
    agent_max_iterations: int = Field(default=10, alias="AGENT_MAX_ITERATIONS")
    agent_system_prompt: str | None = Field(default=None, alias="AGENT_SYSTEM_PROMPT")

    # API server
    agent_host: str = Field(default="0.0.0.0", alias="AGENT_HOST")
    agent_port: int = Field(default=8080, alias="AGENT_PORT")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @field_validator("openai_temperature")
    @classmethod
    def validate_temperature(cls, value: float) -> float:
        if not 0.0 <= value <= 2.0:
            raise ValueError("OPENAI_TEMPERATURE must be between 0.0 and 2.0")
        return value

    def load_mcp_servers_config(self) -> dict[str, Any]:
        """Load MCP server definitions from inline JSON or a config file."""
        if self.mcp_servers_config_json:
            return json.loads(self.mcp_servers_config_json)

        config_path = Path(self.mcp_servers_config_path)
        if not config_path.exists():
            raise FileNotFoundError(
                f"MCP servers config not found at {config_path}. "
                "Set MCP_SERVERS_CONFIG_PATH or MCP_SERVERS_CONFIG_JSON."
            )

        with config_path.open(encoding="utf-8") as handle:
            payload = json.load(handle)

        if "mcpServers" not in payload:
            raise ValueError("MCP config must contain an 'mcpServers' object")

        return payload

    @property
    def default_system_prompt(self) -> str:
        if self.agent_system_prompt:
            return self.agent_system_prompt

        return (
            "You are a helpful assistant with access to external tools via MCP servers. "
            "Analyze the user's request and call the appropriate tools when you need "
            "external data or actions. Prefer tool usage over guessing. "
            "Summarize tool results clearly and cite which tools you used."
        )


def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
