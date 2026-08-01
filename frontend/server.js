"use strict";

const path = require("path");
const express = require("express");
const { createProxyMiddleware } = require("http-proxy-middleware");

const PORT = Number(process.env.PORT || 3000);
const AGENT_API_URL = (process.env.AGENT_API_URL || "http://localhost:8080").replace(
  /\/$/,
  ""
);

const app = express();

app.get("/api/config", (_req, res) => {
  res.json({
    agentApiUrl: "/api",
    proxiedTo: AGENT_API_URL,
  });
});

app.use(
  "/api",
  createProxyMiddleware({
    target: AGENT_API_URL,
    changeOrigin: true,
    pathRewrite: { "^/api": "" },
    on: {
      error(err, _req, res) {
        if (!res.headersSent) {
          res.writeHead(502, { "Content-Type": "application/json" });
        }
        res.end(
          JSON.stringify({
            detail: `Unable to reach agent API at ${AGENT_API_URL}`,
            error: err.message,
          })
        );
      },
    },
  })
);

app.use(express.static(path.join(__dirname, "public")));

app.get("*", (_req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`MCP Agent UI listening on http://0.0.0.0:${PORT}`);
  console.log(`Proxying /api -> ${AGENT_API_URL}`);
});
