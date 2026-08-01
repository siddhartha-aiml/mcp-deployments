"""Sample MCP server bundled for local development and Docker demos."""

from __future__ import annotations

from datetime import UTC, datetime

from fastmcp import FastMCP

mcp = FastMCP(
    name="Sample Data Server",
    instructions="Provides sample lookup tools for testing the MCP agent.",
)


@mcp.tool
def get_current_time() -> dict[str, str]:
    """Return the current UTC timestamp."""
    return {"utc_time": datetime.now(UTC).isoformat()}


@mcp.tool
def echo_message(message: str) -> dict[str, str]:
    """Echo a message back. Useful for verifying MCP connectivity."""
    return {"echo": message}


@mcp.tool
def lookup_status(service: str) -> dict[str, str]:
    """Return a mock operational status for a named service."""
    normalized = service.strip().lower()
    statuses = {
        "api": "healthy",
        "database": "healthy",
        "cache": "degraded",
        "worker": "healthy",
    }
    return {
        "service": normalized,
        "status": statuses.get(normalized, "unknown"),
        "checked_at": datetime.now(UTC).isoformat(),
    }


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
