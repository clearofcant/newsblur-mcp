# newsblur-mcp

An MCP server that connects AI assistants to the [NewsBlur](https://newsblur.com) RSS reader API. Read feeds, manage subscriptions, star stories, and more — all through the Model Context Protocol.

## Requirements

- Python 3.13+
- A NewsBlur account

## Installation

```bash
uv sync
```

## Authentication

Set one of the following environment variable combinations:

**Option 1: Session cookie** (recommended — avoids sending credentials)

```bash
export NEWSBLUR_SESSIONID="your-session-id"
```

**Option 2: Username/password**

```bash
export NEWSBLUR_USERNAME="your-username"
export NEWSBLUR_PASSWORD="your-password"
```

## Usage

### Claude Code

Add to your Claude Code MCP config (`~/.claude/claude_code_config.json`):

```json
{
  "mcpServers": {
    "newsblur": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/newsblur-mcp", "newsblur-mcp"],
      "env": {
        "NEWSBLUR_SESSIONID": "your-session-id"
      }
    }
  }
}
```

### MCP Inspector

```bash
uv run mcp dev src/newsblur_mcp/server.py
```

### Direct

```bash
uv run newsblur-mcp
```

## Tools

### Reading

| Tool | Description |
|------|-------------|
| `get_feeds` | List all subscribed feeds and folders |
| `get_feed_stories` | Fetch stories from a single feed |
| `get_river_stories` | Fetch stories from multiple feeds (river view) |
| `get_starred_stories` | Fetch starred/saved stories, optionally by tag |
| `get_unread_story_hashes` | Get hashes of all unread stories |
| `get_original_text` | Fetch the original full-text content of a story |
| `search_stories` | Search stories by keyword |

### Story Actions

| Tool | Description |
|------|-------------|
| `mark_stories_read` | Mark one or more stories as read |
| `mark_story_unread` | Mark a story as unread |
| `star_story` | Star/save a story, optionally with tags |
| `unstar_story` | Remove a star from a story |
| `mark_feed_read` | Mark all stories in a feed as read |
| `mark_all_read` | Mark all stories as read (optionally older than N days) |

### Feed Management

| Tool | Description |
|------|-------------|
| `add_feed` | Subscribe to a new feed by URL |
| `delete_feed` | Unsubscribe from a feed |
| `rename_feed` | Rename a feed |
| `move_feed` | Move a feed between folders |
| `discover_feeds` | Search for new feeds by URL or keyword |

### Folder Management

| Tool | Description |
|------|-------------|
| `add_folder` | Create a new folder |
| `delete_folder` | Delete a folder |
| `rename_folder` | Rename a folder |
| `move_folder` | Move a folder to a different parent |

## Development

```bash
# Install dev dependencies
uv sync --group dev

# Run tests
uv run pytest

# Run a single test
uv run pytest tests/test_client.py::test_auth_login
```
