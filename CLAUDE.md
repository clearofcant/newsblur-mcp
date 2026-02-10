# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- `uv run pytest` — run all tests
- `uv run pytest tests/test_client.py::test_auth_login` — run a single test
- `uv run mcp dev src/newsblur_mcp/server.py` — MCP inspector
- `uv run newsblur-mcp` — run the server directly

No linter or formatter is configured.

## Architecture

Three-layer design: `client.py` (async HTTP wrapper), `server.py` (MCP tool layer), and the Attention Offensive Line (`profile.py` + `digest.py`).

- **client.py** — `NewsBlurClient` wraps the NewsBlur API using `httpx.AsyncClient`. Every method calls `_ensure_authenticated()` first (lazy init). Auth supports `NEWSBLUR_SESSIONID` cookie or `NEWSBLUR_USERNAME`/`NEWSBLUR_PASSWORD` login. All methods return raw `dict` from `response.json()`.
- **server.py** — FastMCP server exposing 30 tools (22 base + 8 Offensive Line). Each tool is a thin async function decorated with `@mcp.tool()` and `@handle_errors`. Tools call into the client singleton (`_get_client()`) and profile singleton (`_get_profile()`). Story-returning tools pass results through `_format_stories()` which condenses field names and truncates `story_content` to 500 chars.
- **profile.py** — `InterestProfile` manages a JSON file at `~/.newsblur-mcp/profile.json` (configurable via `NEWSBLUR_PROFILE_PATH` env var). Stores topics of interest, filtering rules, and feedback history. Provides `get_context_prompt()` which renders the profile as text for LLM context.
- **digest.py** — Formats filtered stories as plain text or HTML digests. Sends email via SMTP (configured with `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` env vars).
- **Decorator order matters:** `@mcp.tool()` must be outermost, `@handle_errors` inner.

### Attention Offensive Line — Design

The Offensive Line is an intelligent feed filter where **Claude itself is the intelligence layer**. Instead of embedding a second LLM call inside the server, the architecture works like this:

1. `get_offensive_line_briefing()` returns unread stories **plus** the user's interest profile context
2. Claude reads the profile context and filters stories based on topics, rules, and feedback history
3. The user gives feedback ("interesting" / "not interesting") through conversation
4. `record_story_feedback()` persists that feedback, improving future filtering
5. `generate_digest()` / `email_digest()` deliver curated summaries

The 8 Offensive Line tools: `get_offensive_line_briefing`, `record_story_feedback`, `get_interest_profile`, `add_interest`, `remove_interest`, `add_filter_rule`, `remove_filter_rule`, `generate_digest`, `email_digest`.

## Key Patterns

- **Repeated params:** NewsBlur API uses repeated form fields for lists (e.g., `story_hash=a&story_hash=b`). Use list-of-tuples with httpx, not dicts.
- **Error handling:** `@handle_errors` catches `httpx.HTTPStatusError`, `httpx.ConnectError`, and `ValueError`, returning user-friendly strings instead of raising.
- **Story formatting:** `_format_stories()` renames API fields (e.g., `story_title` → `title`, `story_permalink` → `url`) and converts `read_status` (0/1) to bool.
- **httpx cookie handling:** `httpx.AsyncClient` automatically captures cookies from the login response — no manual cookie extraction needed.

## Testing

- Tests use `pytest-asyncio` with `asyncio_mode = "auto"` (no need for `@pytest.mark.asyncio` on new tests, but existing tests use it).
- **Client tests** (`test_client.py`): Mock `httpx.AsyncClient` via `_authenticated_client()` helper that injects an `AsyncMock` after auth. Use `MagicMock` (not `AsyncMock`) for response objects since `response.json()` and `raise_for_status()` are sync.
- **Server tests** (`test_server.py`): Mock the client singleton via `patch("newsblur_mcp.server._get_client")` fixture. Call tool functions directly (they're regular async functions).
- **Profile tests** (`test_profile.py`): Use `tmp_path` fixture to create isolated profile files. No mocking needed — tests exercise the real `InterestProfile` against temp files.
- **Digest tests** (`test_digest.py`): Test text/HTML formatting with sample stories. Mock `smtplib.SMTP` for email tests.
- **Offensive Line tests** (`test_offensive_line.py`): Mock both `_get_client` and `_get_profile` (using temp-file-backed `InterestProfile`). Test the full tool → profile → response pipeline.
