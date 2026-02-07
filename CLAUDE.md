# NewsBlur MCP Server

## Project Structure

- `src/newsblur_mcp/client.py` — `NewsBlurClient` wrapping the NewsBlur API with httpx
- `src/newsblur_mcp/server.py` — FastMCP server with 22 tools, error handling decorator, story formatter
- `tests/test_client.py` — Client unit tests (mocked httpx)
- `tests/test_server.py` — Server/tool unit tests (mocked client)

## Key Patterns

- **Auth:** Lazy init via `_ensure_authenticated()`. Supports `NEWSBLUR_SESSIONID` cookie or `NEWSBLUR_USERNAME`/`NEWSBLUR_PASSWORD` login.
- **Error handling:** `@handle_errors` decorator on every tool catches httpx errors and ValueError, returns strings.
- **Story formatting:** `_format_stories()` condenses raw API responses, truncates content to 500 chars.
- **Repeated params:** NewsBlur API uses repeated form fields for lists (e.g., `story_hash=a&story_hash=b`). Use list-of-tuples with httpx.
- **Client singleton:** `_get_client()` in server.py creates one `NewsBlurClient` per process.

## Commands

- `uv run pytest` — run tests
- `uv run mcp dev src/newsblur_mcp/server.py` — MCP inspector
- `uv run newsblur-mcp` — run the server directly

## Notes

- httpx.AsyncClient automatically captures cookies from login response — no manual cookie extraction needed.
- NewsBlur API base URL: `https://www.newsblur.com`
- The `read_status` field from the API is 0/1, converted to bool in `_format_stories`.
