# COPILOT BUILD SPEC — Master Chief Executive Agent

## IMPLEMENTATION REQUIREMENTS

1. **Port conflict check:** Before binding, verify ports 8765 and 8000 are free using `socket.connect_ex()`. Fail loudly with a clear message if taken.

2. **Claude Code CLI validation:** On startup run `claude --help` and verify `--output-format` and `--print` flags exist. If missing, disable Tier 2 and log error.

3. **No hot-reload for MCP tools:** When a new tool is built, write the file, update `mcp.yaml`, notify user to restart. No `importlib.reload()`, no watchdog.

4. **ChromaDB Windows install:** `pip install chromadb --prefer-binary`. If fails try `--no-build-isolation`. If still fails set `semantic_memory_enabled: false` and continue. Agent must start even if ChromaDB fails.

5. **Screenshots non-blocking:** Use `asyncio.create_task()` for all screenshot captures. Never `await` them. Discard failures silently.

6. **WebSocket fire-and-forget:** All WebSocket sends use `asyncio.create_task()`. Never `await` sends. Agent never blocks on UI connection.

7. **Memory compaction:** Run in dedicated asyncio task with 60-minute sleep loop. Cancel if over 120 seconds. Never block main loop.

8. **ChromaDB search timeout:** Wrap every query in `asyncio.wait_for(timeout=2.0)`. On timeout return empty results and continue.

9. **Directory naming:** `src/mcp_server/` is the agent's own MCP server. `src/mcp_tools/` is custom MCP tool servers. Never mix these.

10. **Remove from repo structure:** `browser_tool.py`, `vision_tool.py`, `calendar_tool.py`. Add these via MCP server packages in `mcp.yaml` instead.

11. **LM Studio response validation:** After every completion attempt to parse into expected Pydantic model. Retry up to 3 times with `"respond with valid JSON only"` appended. On 3 failures return failed `PlanStep` and escalate to Tier 1.

12. **Self-improvement activates only after 24 hours runtime or 50 completed tasks.** Before that threshold: observe-only mode — collect data but take no action.

13. **Circuit breaker OPEN state:** Tasks skip immediately to next tier in fallback chain. Do not queue waiting for recovery.

14. **Copilot token refresh:** Check expiry within 24 hours before every Tier 1 call. Auto-refresh using stored refresh token. On failure disable Tier 1 and fall to Tier 2.

15. **Claude Code turn limit:** If `--max-turns` is reached without a completion indicator in JSON output, treat as failure and escalate to Tier 3. Never apply partial results.

16. **MCP server rate limit:** Max 60 tool calls per minute per connected client. Return error immediately on limit — do not queue.

17. **Pause behavior:** Finish current step then stop. Do not abandon mid-step. Queue holds. Resume picks up from next queued task.

18. **Carousel thumbnails:** Resize to 400px wide using Pillow before storing. Full resolution stays on disk. Fetch from disk on click-to-enlarge.

19. **Checkpoint contents:** Save to `data/checkpoint.json` containing active task list with step index, task queue, safety mode, circuit breaker states, memory session buffer. On crash reload and resume from last completed step index.

20. **Node.js version check:** `setup.ps1` requires Node 18.0.0 minimum. Check before any npm installs. Print error with https://nodejs.org link and exit if below 18.

21. **Task queue overflow:** If `max_concurrent_tasks` is reached, add to FIFO queue. Notify user immediately. Warn when queue exceeds 10 items.

22. **LM Studio timeout:** 120 seconds, configurable in `models.yaml`. On timeout do not retry — escalate directly to Tier 1. Log timeout duration.

23. **WebSocket reconnect state:** On reconnect push current full state immediately — active task, last 10 carousel items, safety mode, last 100 reasoning lines, task queue.
