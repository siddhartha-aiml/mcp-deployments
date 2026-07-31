"""Core agent loop: LLM decides when to call MCP tools via FastMCP."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from mcp_agent.config import Settings
from mcp_agent.llm import LLMClient
from mcp_agent.mcp_manager import MCPManager

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Final agent output and execution trace."""

    answer: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    iterations: int = 0


class MCPAgent:
    """Agent that uses GPT-5-mini and FastMCP to fetch data on demand."""

    def __init__(self, settings: Settings, mcp_manager: MCPManager, llm: LLMClient) -> None:
        self._settings = settings
        self._mcp = mcp_manager
        self._llm = llm

    async def run(self, user_message: str, conversation: list[dict[str, Any]] | None = None) -> AgentResponse:
        """Process a user message, calling MCP tools when the LLM requests them."""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._settings.default_system_prompt},
        ]

        if conversation:
            messages.extend(conversation)

        messages.append({"role": "user", "content": user_message})

        openai_tools = self._mcp.to_openai_tools()
        if not openai_tools:
            logger.warning("No MCP tools discovered; agent will answer without tool access")

        tool_trace: list[dict[str, Any]] = []
        iterations = 0

        while iterations < self._settings.agent_max_iterations:
            iterations += 1
            assistant_message = await self._llm.chat(messages, tools=openai_tools or None)

            assistant_payload: dict[str, Any] = {
                "role": "assistant",
                "content": assistant_message.content or "",
            }

            if assistant_message.tool_calls:
                assistant_payload["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in assistant_message.tool_calls
                ]

            messages.append(assistant_payload)

            if not assistant_message.tool_calls:
                return AgentResponse(
                    answer=assistant_message.content or "",
                    tool_calls=tool_trace,
                    iterations=iterations,
                )

            for call in assistant_message.tool_calls:
                tool_name = call.function.name
                try:
                    arguments = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}

                result = await self._mcp.call_tool(tool_name, arguments)
                tool_trace.append(
                    {
                        "tool": tool_name,
                        "arguments": arguments,
                        "result_preview": result[:500],
                    }
                )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )

        logger.warning("Agent reached max iterations (%s)", self._settings.agent_max_iterations)
        final = await self._llm.chat(messages, tools=None)
        return AgentResponse(
            answer=final.content or "Unable to complete the request within iteration limits.",
            tool_calls=tool_trace,
            iterations=iterations,
        )
