"""Command-line interface for the MCP agent."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

import uvicorn

from mcp_agent.agent import MCPAgent
from mcp_agent.config import get_settings
from mcp_agent.llm import LLMClient
from mcp_agent.mcp_manager import MCPManager


async def _run_chat(message: str) -> int:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    mcp_config = settings.load_mcp_servers_config()

    async with MCPManager(mcp_config, timeout=settings.mcp_client_timeout) as mcp_manager:
        agent = MCPAgent(settings, mcp_manager, LLMClient(settings))
        result = await agent.run(message)

        print(result.answer)
        if result.tool_calls:
            print("\n--- Tool calls ---")
            print(json.dumps(result.tool_calls, indent=2))

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="MCP Agent powered by FastMCP and GPT-5-mini")
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve_parser = subparsers.add_parser("serve", help="Start the HTTP API server")
    serve_parser.add_argument("--host", default=None)
    serve_parser.add_argument("--port", type=int, default=None)

    chat_parser = subparsers.add_parser("chat", help="Run a single chat turn from the CLI")
    chat_parser.add_argument("message", help="User message")

    args = parser.parse_args()

    if args.command == "serve":
        settings = get_settings()
        host = args.host or settings.agent_host
        port = args.port or settings.agent_port
        uvicorn.run("mcp_agent.api:app", host=host, port=port, reload=False)
        return

    if args.command == "chat":
        raise SystemExit(asyncio.run(_run_chat(args.message)))


if __name__ == "__main__":
    main()
