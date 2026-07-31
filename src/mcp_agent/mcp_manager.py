"""FastMCP client manager for discovering and calling MCP server tools."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from fastmcp import Client
from fastmcp.exceptions import ToolError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MCPToolDefinition:
    """Normalized MCP tool metadata exposed to the LLM."""

    name: str
    description: str
    input_schema: dict[str, Any]
    server_label: str | None = None


class MCPManager:
    """Manages FastMCP client connections and tool execution."""

    def __init__(self, mcp_config: dict[str, Any], timeout: float = 60.0) -> None:
        self._mcp_config = mcp_config
        self._timeout = timeout
        self._client: Client | None = None
        self._tools: list[MCPToolDefinition] = []

    async def __aenter__(self) -> MCPManager:
        self._client = Client(self._mcp_config, timeout=self._timeout)
        await self._client.__aenter__()
        await self._refresh_tools()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._client is not None:
            await self._client.__aexit__(exc_type, exc, tb)
            self._client = None

    @property
    def tools(self) -> list[MCPToolDefinition]:
        return list(self._tools)

    async def _refresh_tools(self) -> None:
        if self._client is None:
            raise RuntimeError("MCP client is not connected")

        discovered: list[MCPToolDefinition] = []
        raw_tools = await self._client.list_tools()

        for tool in raw_tools:
            input_schema = tool.inputSchema or {"type": "object", "properties": {}}
            discovered.append(
                MCPToolDefinition(
                    name=tool.name,
                    description=tool.description or f"MCP tool: {tool.name}",
                    input_schema=input_schema,
                    server_label=_extract_server_label(tool.name),
                )
            )

        self._tools = discovered
        logger.info("Discovered %s MCP tools", len(self._tools))

    def to_openai_tools(self) -> list[dict[str, Any]]:
        """Convert discovered MCP tools into OpenAI function-calling schema."""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for tool in self._tools
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute an MCP tool and return a string result for the LLM."""
        if self._client is None:
            raise RuntimeError("MCP client is not connected")

        logger.info("Calling MCP tool %s with args=%s", name, arguments)

        try:
            result = await self._client.call_tool(
                name,
                arguments,
                timeout=self._timeout,
                raise_on_error=True,
            )
        except ToolError as exc:
            logger.exception("MCP tool %s failed", name)
            return json.dumps({"error": str(exc), "tool": name})

        if result.data is not None:
            return _serialize(result.data)

        if result.content:
            parts: list[str] = []
            for block in result.content:
                text = getattr(block, "text", None)
                if text:
                    parts.append(text)
            if parts:
                return "\n".join(parts)

        if result.structured_content is not None:
            return _serialize(result.structured_content)

        return json.dumps({"tool": name, "result": "Tool completed with no output"})


def _extract_server_label(tool_name: str) -> str | None:
    if "_" not in tool_name:
        return None
    return tool_name.split("_", 1)[0]


def _serialize(value: Any) -> str:
    if isinstance(value, str):
        return value
    if hasattr(value, "model_dump"):
        return json.dumps(value.model_dump(), default=str)
    if isinstance(value, (dict, list, int, float, bool)) or value is None:
        return json.dumps(value, default=str)
    return str(value)
