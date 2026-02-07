# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- `uv run pytest` — run all tests
- `uv run pytest tests/test_client.py::test_auth_login` — run a single test
- `uv run mcp dev src/newsblur_mcp/server.py` — MCP inspector
- `uv run newsblur-mcp` — run the server directly

No linter or formatter is configured.

## Architecture

Two-layer design: `client.py` (async HTTP wrapper) and `server.py` (MCP tool layer).

- **client.py** — `NewsBlurClient` wraps the NewsBlur API using `httpx.AsyncClient`. Every method calls `_ensure_authenticated()` first (lazy init). Auth supports `NEWSBLUR_SESSIONID` cookie or `NEWSBLUR_USERNAME`/`NEWSBLUR_PASSWORD` login. All methods return raw `dict` from `response.json()`.
- **server.py** — FastMCP server exposing 22 tools. Each tool is a thin async function decorated with `@mcp.tool()` and `@handle_errors`. Tools call into the client singleton (`_get_client()`). Story-returning tools pass results through `_format_stories()` which condenses field names and truncates `story_content` to 500 chars.
- **Decorator order matters:** `@mcp.tool()` must be outermost, `@handle_errors` inner.

## Key Patterns

- **Repeated params:** NewsBlur API uses repeated form fields for lists (e.g., `story_hash=a&story_hash=b`). Use list-of-tuples with httpx, not dicts.
- **Error handling:** `@handle_errors` catches `httpx.HTTPStatusError`, `httpx.ConnectError`, and `ValueError`, returning user-friendly strings instead of raising.
- **Story formatting:** `_format_stories()` renames API fields (e.g., `story_title` → `title`, `story_permalink` → `url`) and converts `read_status` (0/1) to bool.
- **httpx cookie handling:** `httpx.AsyncClient` automatically captures cookies from the login response — no manual cookie extraction needed.

## Testing

- Tests use `pytest-asyncio` with `asyncio_mode = "auto"` (no need for `@pytest.mark.asyncio` on new tests, but existing tests use it).
- **Client tests** (`test_client.py`): Mock `httpx.AsyncClient` via `_authenticated_client()` helper that injects an `AsyncMock` after auth. Use `MagicMock` (not `AsyncMock`) for response objects since `response.json()` and `raise_for_status()` are sync.
- **Server tests** (`test_server.py`): Mock the client singleton via `patch("newsblur_mcp.server._get_client")` fixture. Call tool functions directly (they're regular async functions).
