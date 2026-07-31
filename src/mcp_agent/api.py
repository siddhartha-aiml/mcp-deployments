"""FastAPI HTTP API for the MCP agent."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from mcp_agent.agent import MCPAgent
from mcp_agent.config import Settings, get_settings
from mcp_agent.llm import LLMClient
from mcp_agent.mcp_manager import MCPManager

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User message for the agent")
    conversation: list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional prior conversation turns (OpenAI chat message shape)",
    )


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[dict[str, Any]]
    iterations: int


class AppState:
    settings: Settings
    mcp_manager: MCPManager
    llm: LLMClient
    agent: MCPAgent


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    mcp_config = settings.load_mcp_servers_config()
    mcp_manager = MCPManager(mcp_config, timeout=settings.mcp_client_timeout)
    await mcp_manager.__aenter__()

    llm = LLMClient(settings)
    agent = MCPAgent(settings, mcp_manager, llm)

    app.state.settings = settings
    app.state.mcp_manager = mcp_manager
    app.state.llm = llm
    app.state.agent = agent

    logger.info(
        "MCP agent API ready on %s:%s with %s tools",
        settings.agent_host,
        settings.agent_port,
        len(mcp_manager.tools),
    )

    try:
        yield
    finally:
        await mcp_manager.__aexit__(None, None, None)


def create_app() -> FastAPI:
    app = FastAPI(
        title="MCP Agent",
        description="LLM agent that uses FastMCP to fetch data from MCP servers on demand",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        tools = app.state.mcp_manager.tools
        return {
            "status": "ok",
            "model": app.state.settings.openai_model,
            "tool_count": len(tools),
            "tools": [tool.name for tool in tools],
        }

    @app.post("/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest) -> ChatResponse:
        try:
            response = await app.state.agent.run(
                request.message,
                conversation=request.conversation,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Chat request failed")
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        return ChatResponse(
            answer=response.answer,
            tool_calls=response.tool_calls,
            iterations=response.iterations,
        )

    return app


app = create_app()
