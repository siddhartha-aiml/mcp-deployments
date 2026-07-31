"""CLI entrypoint for the MCP agent."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from mcp_agent.agent import MCPAgent
from mcp_agent.config import get_settings
from mcp_agent.llm import LLMClient
from mcp_agent.mcp_manager import MCPManager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-agent",
        description="LLM agent that uses FastMCP to fetch data from MCP servers on demand",
    )
    parser.add_argument(
        "message",
        nargs="?",
        help="User message to send to the agent. If omitted, read from stdin.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the full AgentResponse as JSON instead of plain text.",
    )
    return parser


async def run_once(message: str, as_json: bool) -> int:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    mcp_config = settings.load_mcp_servers_config()
    llm = LLMClient(settings)

    async with MCPManager(mcp_config, timeout=settings.mcp_client_timeout) as mcp_manager:
        agent = MCPAgent(settings, mcp_manager, llm)
        response = await agent.run(message)

    if as_json:
        print(
            json.dumps(
                {
                    "answer": response.answer,
                    "tool_calls": response.tool_calls,
                    "iterations": response.iterations,
                },
                indent=2,
            )
        )
    else:
        print(response.answer)

    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    message = args.message
    if not message:
        if sys.stdin.isatty():
            parser.error("message is required when stdin is a TTY")
        message = sys.stdin.read().strip()
        if not message:
            parser.error("empty message")

    raise SystemExit(asyncio.run(run_once(message, args.json)))


if __name__ == "__main__":
    main()
