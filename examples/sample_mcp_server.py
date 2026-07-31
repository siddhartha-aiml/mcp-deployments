"""Sample FastMCP server used for local and Docker smoke tests."""

from __future__ import annotations

from datetime import datetime, timezone

from fastmcp import FastMCP

mcp = FastMCP(
    name="sample-data",
    instructions="Demo MCP server that exposes simple data-fetch tools for the agent.",
)


@mcp.tool
def get_current_time(timezone_name: str = "UTC") -> dict[str, str]:
    """Return the current time. Only UTC is supported in this sample."""
    now = datetime.now(timezone.utc)
    return {
        "timezone": timezone_name,
        "iso8601": now.isoformat(),
        "unix_timestamp": str(int(now.timestamp())),
    }


@mcp.tool
def lookup_record(record_id: str) -> dict[str, str | int]:
    """Look up a demo record by id from an in-memory catalog."""
    catalog = {
        "alpha": {"name": "Alpha Widget", "stock": 12, "region": "us-west"},
        "beta": {"name": "Beta Gadget", "stock": 4, "region": "eu-central"},
        "gamma": {"name": "Gamma Device", "stock": 0, "region": "ap-south"},
    }
    record = catalog.get(record_id.lower())
    if record is None:
        return {"record_id": record_id, "status": "not_found"}
    return {"record_id": record_id.lower(), "status": "found", **record}


@mcp.tool
def search_catalog(query: str) -> list[dict[str, str | int]]:
    """Search demo catalog entries by name substring."""
    catalog = [
        {"id": "alpha", "name": "Alpha Widget", "stock": 12},
        {"id": "beta", "name": "Beta Gadget", "stock": 4},
        {"id": "gamma", "name": "Gamma Device", "stock": 0},
    ]
    needle = query.lower().strip()
    return [item for item in catalog if needle in item["name"].lower()]


if __name__ == "__main__":
    mcp.run(show_banner=False)
