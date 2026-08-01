"""FastAPI HTTP service for the MCP agent."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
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
        description="Optional prior chat messages in OpenAI format",
    )


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[dict[str, Any]]
    iterations: int
    available_tools: list[str]


class HealthResponse(BaseModel):
    status: str
    model: str
    tool_count: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    mcp_config = settings.load_mcp_servers_config()
    mcp_manager = MCPManager(mcp_config, timeout=settings.mcp_client_timeout)
    await mcp_manager.__aenter__()

    llm = LLMClient(settings)
    agent = MCPAgent(settings, mcp_manager, llm)

    app.state.settings = settings
    app.state.mcp_manager = mcp_manager
    app.state.agent = agent

    logger.info(
        "MCP agent ready model=%s tools=%s",
        settings.openai_model,
        len(mcp_manager.tools),
    )

    try:
        yield
    finally:
        await mcp_manager.__aexit__(None, None, None)


app = FastAPI(
    title="MCP Agent",
    description="GPT-5-mini agent that fetches data from MCP servers via FastMCP",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings: Settings = app.state.settings
    mcp_manager: MCPManager = app.state.mcp_manager
    return HealthResponse(
        status="ok",
        model=settings.openai_model,
        tool_count=len(mcp_manager.tools),
    )


@app.get("/tools")
async def list_tools() -> dict[str, Any]:
    mcp_manager: MCPManager = app.state.mcp_manager
    return {
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "server": tool.server_label,
            }
            for tool in mcp_manager.tools
        ]
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    agent: MCPAgent = app.state.agent
    mcp_manager: MCPManager = app.state.mcp_manager

    try:
        result = await agent.run(request.message, conversation=request.conversation)
    except Exception as exc:
        logger.exception("Agent request failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ChatResponse(
        answer=result.answer,
        tool_calls=result.tool_calls,
        iterations=result.iterations,
        available_tools=[tool.name for tool in mcp_manager.tools],
    )
