# MCP Agent

An LLM agent that uses **FastMCP** to discover and call tools from MCP servers on demand, powered by **GPT-5-mini**.

The agent inspects available MCP tools at startup, lets the LLM decide which tools to invoke for each request, and executes those calls through the FastMCP client.

## Architecture

```mermaid
flowchart LR
    User --> API[MCP Agent API]
    API --> LLM[GPT-5-mini]
    LLM -->|tool call| MCP[FastMCP Client]
    MCP --> Server1[MCP Server A]
    MCP --> Server2[MCP Server B]
    Server1 --> MCP
    Server2 --> MCP
    MCP --> LLM
    LLM --> API
    API --> User
```

## Quick start

### 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```bash
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-5-mini
```

### 2. Configure MCP servers

Edit `config/mcp_servers.json` (Claude Desktop compatible format):

```json
{
  "mcpServers": {
    "sample": {
      "url": "http://sample-mcp-server:8000/mcp"
    }
  }
}
```

For local development without Docker, use `config/mcp_servers.local.json`:

```json
{
  "mcpServers": {
    "sample": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

You can also point to stdio servers:

```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["./mcp_servers/sample_server.py"]
    }
  }
}
```

Or provide inline JSON via `MCP_SERVERS_CONFIG_JSON` in `.env`.

### 3. Run with Docker (recommended)

```bash
docker compose up --build
```

Services:

| Service | URL | Description |
|---------|-----|-------------|
| `mcp-frontend` | http://localhost:3000 | Chat UI (Node.js) |
| `mcp-agent` | http://localhost:8080 | Agent HTTP API |
| `sample-mcp-server` | http://localhost:8000/mcp | Demo MCP server |

Open the UI at [http://localhost:3000](http://localhost:3000).

Health check:

```bash
curl http://localhost:8080/health
```

Chat request:

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the current UTC time?"}'
```

List discovered tools:

```bash
curl http://localhost:8080/tools
```

### 4. Run locally (without Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

# Terminal 1: sample MCP server
python mcp_servers/sample_server.py

# Terminal 2: agent API
export MCP_SERVERS_CONFIG_PATH=./config/mcp_servers.local.json
mcp-agent serve

# Terminal 3: Node.js frontend
cd frontend
npm install
AGENT_API_URL=http://localhost:8080 npm start
```

Then open [http://localhost:3000](http://localhost:3000). The UI proxies `/api` to the agent.

Single-turn CLI:

```bash
export MCP_SERVERS_CONFIG_PATH=./config/mcp_servers.local.json
mcp-agent chat "Check status of the api service"
```

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(required)* | OpenAI API key |
| `OPENAI_MODEL` | `gpt-5-mini` | LLM model name |
| `OPENAI_BASE_URL` | — | Optional API base URL |
| `OPENAI_TEMPERATURE` | `0.2` | Sampling temperature |
| `OPENAI_MAX_TOKENS` | `4096` | Max completion tokens |
| `MCP_SERVERS_CONFIG_PATH` | `/app/config/mcp_servers.json` | MCP servers config file |
| `MCP_SERVERS_CONFIG_JSON` | — | Inline MCP config (overrides path) |
| `MCP_CLIENT_TIMEOUT` | `60` | MCP tool call timeout (seconds) |
| `AGENT_MAX_ITERATIONS` | `10` | Max LLM/tool loop iterations |
| `AGENT_SYSTEM_PROMPT` | — | Custom system prompt |
| `AGENT_HOST` | `0.0.0.0` | API bind host |
| `AGENT_PORT` | `8080` | API bind port |
| `LOG_LEVEL` | `INFO` | Logging level |

## API

### `GET /health`

Returns agent status, configured model, and discovered tool count.

### `GET /tools`

Lists MCP tools discovered from configured servers.

### `POST /chat`

```json
{
  "message": "Your question here",
  "conversation": []
}
```

Response:

```json
{
  "answer": "...",
  "tool_calls": [],
  "iterations": 1,
  "available_tools": ["get_current_time", "echo_message", "lookup_status"]
}
```

## Frontend

The Node.js UI lives in `frontend/`:

- Express serves the chat page on port `3000`
- `/api/*` is proxied to the agent (`AGENT_API_URL`, default `http://localhost:8080`)
- Shows agent health, discovered MCP tools, chat history, and tool-call traces

```bash
cd frontend
npm install
AGENT_API_URL=http://localhost:8080 npm start
```

## Project layout

```
.
├── config/
│   ├── mcp_servers.json          # Docker MCP config
│   └── mcp_servers.local.json    # Local dev MCP config
├── frontend/
│   ├── public/                   # Chat UI (HTML/CSS/JS)
│   ├── server.js                 # Express + API proxy
│   ├── package.json
│   └── Dockerfile
├── mcp_servers/
│   └── sample_server.py          # Example FastMCP server
├── src/mcp_agent/
│   ├── agent.py                  # Agent loop
│   ├── api.py                    # FastAPI service
│   ├── cli.py                    # CLI entrypoint
│   ├── config.py                 # Settings
│   ├── llm.py                    # OpenAI client
│   └── mcp_manager.py            # FastMCP client wrapper
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## License

Apache-2.0
