(() => {
  const API_BASE = "/api";

  const els = {
    healthStatus: document.getElementById("healthStatus"),
    healthLabel: document.getElementById("healthLabel"),
    toolCount: document.getElementById("toolCount"),
    toolList: document.getElementById("toolList"),
    refreshToolsBtn: document.getElementById("refreshToolsBtn"),
    welcome: document.getElementById("welcome"),
    messages: document.getElementById("messages"),
    chatScroll: document.getElementById("chatScroll"),
    chatForm: document.getElementById("chatForm"),
    messageInput: document.getElementById("messageInput"),
    sendBtn: document.getElementById("sendBtn"),
    suggestions: document.getElementById("suggestions"),
  };

  /** @type {{role: string, content: string}[]} */
  let conversation = [];
  let busy = false;

  function setHealth(state, label) {
    els.healthStatus.dataset.state = state;
    els.healthLabel.textContent = label;
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  async function fetchJson(url, options) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = data.detail || data.error || response.statusText;
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return data;
  }

  function renderTools(tools) {
    els.toolCount.textContent =
      tools.length === 1 ? "1 tool ready" : `${tools.length} tools ready`;

    if (!tools.length) {
      els.toolList.innerHTML =
        '<li class="tool-item"><strong>No tools discovered</strong><span>Check MCP server config and restart the agent.</span></li>';
      return;
    }

    els.toolList.innerHTML = tools
      .map(
        (tool, index) => `
        <li class="tool-item" style="animation-delay: ${index * 0.05}s">
          <strong>${escapeHtml(tool.name)}</strong>
          <span>${escapeHtml(tool.description || "No description")}</span>
          <em>${escapeHtml(tool.server || "mcp")}</em>
        </li>`
      )
      .join("");
  }

  async function loadHealthAndTools() {
    try {
      const health = await fetchJson(`${API_BASE}/health`);
      setHealth("ok", `${health.model} · ${health.tool_count} tools`);
    } catch (error) {
      setHealth("error", "Agent offline");
      console.error(error);
    }

    try {
      const payload = await fetchJson(`${API_BASE}/tools`);
      renderTools(payload.tools || []);
    } catch (error) {
      els.toolCount.textContent = "Unavailable";
      els.toolList.innerHTML = `<li class="tool-item"><strong>Could not load tools</strong><span>${escapeHtml(
        error.message
      )}</span></li>`;
    }
  }

  function ensureThreadVisible() {
    els.welcome.hidden = true;
    els.messages.hidden = false;
  }

  function appendMessage(role, content, extras = {}) {
    ensureThreadVisible();

    const wrap = document.createElement("article");
    wrap.className = `message ${role}`;

    const meta = document.createElement("div");
    meta.className = "message-meta";
    meta.textContent = role === "user" ? "You" : "Agent";

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    if (extras.typing) {
      bubble.innerHTML =
        '<div class="typing" aria-label="Agent is thinking"><span></span><span></span><span></span></div>';
    } else {
      bubble.textContent = content;
    }

    wrap.append(meta, bubble);

    if (extras.toolCalls?.length) {
      const details = document.createElement("details");
      details.className = "tool-trace";
      details.open = extras.toolCalls.length <= 2;

      const summary = document.createElement("summary");
      summary.textContent =
        extras.toolCalls.length === 1
          ? "1 tool call"
          : `${extras.toolCalls.length} tool calls`;
      details.append(summary);

      for (const call of extras.toolCalls) {
        const block = document.createElement("div");
        block.className = "tool-call";
        block.innerHTML = `
          <div><strong>${escapeHtml(call.tool)}</strong></div>
          <div>Args: <code>${escapeHtml(JSON.stringify(call.arguments || {}))}</code></div>
          <div>Result: <code>${escapeHtml(call.result_preview || "")}</code></div>
        `;
        details.append(block);
      }

      wrap.append(details);
    }

    if (extras.iterations != null) {
      const iter = document.createElement("div");
      iter.className = "message-meta";
      iter.textContent = `${extras.iterations} iteration${extras.iterations === 1 ? "" : "s"}`;
      wrap.append(iter);
    }

    els.messages.append(wrap);
    els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
    return wrap;
  }

  function appendError(message) {
    ensureThreadVisible();
    const banner = document.createElement("div");
    banner.className = "error-banner";
    banner.textContent = message;
    els.messages.append(banner);
    els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
  }

  function autoGrow() {
    const el = els.messageInput;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 144)}px`;
  }

  function setBusy(next) {
    busy = next;
    els.sendBtn.disabled = next;
    els.messageInput.disabled = next;
  }

  async function sendMessage(rawText) {
    const text = rawText.trim();
    if (!text || busy) return;

    setBusy(true);
    appendMessage("user", text);
    els.messageInput.value = "";
    autoGrow();

    const typing = appendMessage("assistant", "", { typing: true });

    try {
      const result = await fetchJson(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          conversation,
        }),
      });

      typing.remove();
      appendMessage("assistant", result.answer || "(empty response)", {
        toolCalls: result.tool_calls || [],
        iterations: result.iterations,
      });

      conversation.push({ role: "user", content: text });
      conversation.push({ role: "assistant", content: result.answer || "" });

      if (Array.isArray(result.available_tools)) {
        // Keep sidebar labels fresh without another round-trip when possible.
        const names = new Set(result.available_tools);
        const items = [...els.toolList.querySelectorAll(".tool-item strong")].map((node) =>
          node.textContent.trim()
        );
        if (items.length !== names.size || items.some((name) => !names.has(name))) {
          loadHealthAndTools();
        }
      }
    } catch (error) {
      typing.remove();
      appendError(error.message || "Request failed");
    } finally {
      setBusy(false);
      els.messageInput.focus();
    }
  }

  els.chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage(els.messageInput.value);
  });

  els.messageInput.addEventListener("input", autoGrow);

  els.messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage(els.messageInput.value);
    }
  });

  els.suggestions.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-prompt]");
    if (!button) return;
    sendMessage(button.dataset.prompt || "");
  });

  els.refreshToolsBtn.addEventListener("click", () => {
    setHealth("loading", "Refreshing…");
    loadHealthAndTools();
  });

  loadHealthAndTools();
  els.messageInput.focus();
})();
