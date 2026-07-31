# MCP Agent

LLM agent that uses **FastMCP** to fetch data from MCP servers on demand. Default model: **gpt-5-mini**.

The agent discovers tools from configured MCP servers, exposes them to the model as OpenAI function calls, and executes tool requests through the FastMCP client.

## Features

- FastMCP client manager (multi-server `mcpServers` config)
- OpenAI chat completions loop with tool calling (`gpt-5-mini` by default)
- CLI (`mcp-agent`) and HTTP API (`/chat`, `/health`)
- Sample MCP server for local/Docker smoke tests
- Docker + Compose deployment

## Quick start (local)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

cp .env.example .env
# set OPENAI_API_KEY and point MCP config at the local sample server
```

Use a local MCP config path:

```bash
export OPENAI_API_KEY=sk-...
export MCP_SERVERS_CONFIG_PATH=./config/mcp_servers.local.json

# CLI
mcp-agent "What is in stock for record alpha?"

# HTTP API
uvicorn mcp_agent.api:app --host 0.0.0.0 --port 8080
```

Health check:

```bash
curl http://localhost:8080/health
```

Chat:

```bash
curl -X POST http://localhost:8080/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Look up record beta and summarize stock"}'
```

## Docker deployment

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY

docker compose up --build -d
curl http://localhost:8080/health
```

The container image installs the package, mounts `config/` and `examples/`, and starts:

```text
uvicorn mcp_agent.api:app --host 0.0.0.0 --port 8080
```

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | OpenAI API key |
| `OPENAI_MODEL` | `gpt-5-mini` | Chat model |
| `OPENAI_BASE_URL` | unset | Optional custom OpenAI-compatible base URL |
| `OPENAI_TEMPERATURE` | `0.2` | Sampling temperature |
| `OPENAI_MAX_TOKENS` | `4096` | Max completion tokens |
| `MCP_SERVERS_CONFIG_PATH` | `/app/config/mcp_servers.json` | Path to MCP servers JSON |
| `MCP_SERVERS_CONFIG_JSON` | unset | Inline JSON override (takes precedence) |
| `MCP_CLIENT_TIMEOUT` | `60` | FastMCP client/tool timeout (seconds) |
| `AGENT_MAX_ITERATIONS` | `10` | Max tool-calling loop iterations |
| `AGENT_SYSTEM_PROMPT` | built-in | Optional system prompt override |
| `AGENT_HOST` | `0.0.0.0` | API bind host |
| `AGENT_PORT` | `8080` | API bind port |
| `LOG_LEVEL` | `INFO` | Logging level |

See `.env.example` for a ready-to-copy template.

## MCP server config

`config/mcp_servers.json` (Docker) and `config/mcp_servers.local.json` (local) follow the standard shape:

```json
{
  "mcpServers": {
    "sample": {
      "command": "python",
      "args": ["./examples/sample_mcp_server.py"]
    }
  }
}
```

Add remote HTTP MCP servers with `"url": "https://example.com/mcp"` instead of `command`/`args`.

## Project layout

```text
src/mcp_agent/
  agent.py         # LLM + FastMCP tool loop
  api.py           # FastAPI app
  cli.py           # CLI entrypoint
  config.py        # pydantic-settings / env loading
  llm.py           # OpenAI client
  mcp_manager.py   # FastMCP Client wrapper
config/            # MCP server definitions
examples/          # sample FastMCP server
Dockerfile
docker-compose.yml
```

## Sample MCP tools

The included sample server exposes:

- `get_current_time`
- `lookup_record`
- `search_catalog`
