"""OpenAI LLM integration for GPT-5-mini."""

from __future__ import annotations

import logging
from typing import Any

from openai import AsyncOpenAI

from mcp_agent.config import Settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Thin wrapper around the OpenAI chat completions API."""

    def __init__(self, settings: Settings) -> None:
        client_kwargs: dict[str, Any] = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            client_kwargs["base_url"] = settings.openai_base_url

        self._client = AsyncOpenAI(**client_kwargs)
        self._model = settings.openai_model
        self._temperature = settings.openai_temperature
        self._max_tokens = settings.openai_max_tokens

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Any:
        """Send a chat completion request and return the assistant message."""
        request: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }

        if tools:
            request["tools"] = tools
            request["tool_choice"] = "auto"

        logger.debug("LLM request model=%s messages=%s", self._model, len(messages))
        response = await self._client.chat.completions.create(**request)
        return response.choices[0].message
