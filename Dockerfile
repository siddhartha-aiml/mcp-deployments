FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MCP_SERVERS_CONFIG_PATH=/app/config/mcp_servers.json \
    AGENT_HOST=0.0.0.0 \
    AGENT_PORT=8080

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml README.md ./
COPY src ./src
COPY config ./config
COPY examples ./examples

RUN pip install --upgrade pip \
    && pip install -r requirements.txt \
    && pip install .

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${AGENT_PORT}/health" || exit 1

CMD ["sh", "-c", "uvicorn mcp_agent.api:app --host ${AGENT_HOST} --port ${AGENT_PORT}"]
