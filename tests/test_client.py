from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from newsblur_mcp.client import NewsBlurClient


def _mock_response(json_data):
    """Return a MagicMock that behaves like an httpx.Response.

    httpx.Response.json() and .raise_for_status() are synchronous,
    so we use MagicMock (not AsyncMock) to avoid returning coroutines.
    """
    resp = MagicMock()
    resp.json.return_value = json_data
    resp.raise_for_status.return_value = None
    return resp


# ── Helpers ──────────────────────────────────────────────────────────

async def _authenticated_client():
    """Create a NewsBlurClient with a session_id and replace the
    internal httpx client with an AsyncMock after authentication."""
    client = NewsBlurClient(session_id="fake-session")
    await client._ensure_authenticated()
    mock_http = AsyncMock()
    client._client = mock_http
    return client, mock_http


# ── Auth Tests ───────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_auth_session_id():
    """Creating a client with session_id produces an httpx client
    whose cookies contain the newsblur_sessionid."""
    with patch("newsblur_mcp.client.httpx.AsyncClient") as MockAsyncClient:
        mock_instance = AsyncMock()
        MockAsyncClient.return_value = mock_instance

        client = NewsBlurClient(session_id="my-session-id")
        await client._ensure_authenticated()

        MockAsyncClient.assert_called_once_with(
            base_url="https://www.newsblur.com",
            cookies={"newsblur_sessionid": "my-session-id"},
        )
        assert client._client is mock_instance


@pytest.mark.asyncio
async def test_auth_login():
    """Creating a client with username/password POSTs to /api/login
    with the correct form data."""
    with patch("newsblur_mcp.client.httpx.AsyncClient") as MockAsyncClient:
        mock_instance = AsyncMock()
        mock_login_resp = _mock_response({"authenticated": True})
        mock_instance.post.return_value = mock_login_resp
        MockAsyncClient.return_value = mock_instance

        client = NewsBlurClient(username="alice", password="s3cret")
        await client._ensure_authenticated()

        MockAsyncClient.assert_called_once_with(
            base_url="https://www.newsblur.com",
        )
        mock_instance.post.assert_called_once_with(
            "/api/login",
            data={"username": "alice", "password": "s3cret"},
        )
        mock_login_resp.raise_for_status.assert_called_once()


@pytest.mark.asyncio
async def test_auth_no_credentials():
    """Creating a client with no credentials raises ValueError."""
    client = NewsBlurClient()
    with pytest.raises(ValueError, match="Authentication required"):
        await client._ensure_authenticated()


# ── Reading Tests ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_feeds():
    """get_feeds() returns the JSON payload from /reader/feeds."""
    client, mock_http = await _authenticated_client()
    expected = {"feeds": {"1": {"feed_title": "Example"}}}
    mock_http.get.return_value = _mock_response(expected)

    result = await client.get_feeds()

    mock_http.get.assert_called_once_with("/reader/feeds")
    assert result == expected


@pytest.mark.asyncio
async def test_get_feed_stories():
    """get_feed_stories() hits the correct URL with the right params."""
    client, mock_http = await _authenticated_client()
    expected = {"stories": [{"title": "Hello"}]}
    mock_http.get.return_value = _mock_response(expected)

    result = await client.get_feed_stories(
        feed_id=42, page=2, order="oldest", read_filter="unread",
        include_content=False,
    )

    mock_http.get.assert_called_once_with(
        "/reader/feed/42",
        params={
            "page": 2,
            "order": "oldest",
            "read_filter": "unread",
            "include_story_content": False,
        },
    )
    assert result == expected


# ── Story Action Tests ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_mark_stories_read():
    """mark_stories_read() POSTs story hashes as repeated form fields."""
    client, mock_http = await _authenticated_client()
    expected = {"result": "ok"}
    mock_http.post.return_value = _mock_response(expected)

    hashes = ["abc123", "def456"]
    result = await client.mark_stories_read(hashes)

    mock_http.post.assert_called_once_with(
        "/reader/mark_story_hashes_as_read",
        data=[("story_hash", "abc123"), ("story_hash", "def456")],
    )
    assert result == expected


@pytest.mark.asyncio
async def test_star_story_with_tags():
    """star_story() sends story_hash and user_tags as repeated form fields."""
    client, mock_http = await _authenticated_client()
    expected = {"result": "ok"}
    mock_http.post.return_value = _mock_response(expected)

    result = await client.star_story("hash99", user_tags=["python", "news"])

    mock_http.post.assert_called_once_with(
        "/reader/mark_story_hash_as_starred",
        data=[
            ("story_hash", "hash99"),
            ("user_tags", "python"),
            ("user_tags", "news"),
        ],
    )
    assert result == expected


# ── Feed Management Tests ────────────────────────────────────────────


@pytest.mark.asyncio
async def test_discover_feeds():
    """discover_feeds() merges results from search_feed and
    feed_autocomplete into a single dict."""
    client, mock_http = await _authenticated_client()

    search_data = {"feeds": [{"url": "https://example.com/feed"}]}
    autocomplete_data = {"feeds": [{"label": "Example Blog"}]}

    # The method calls get() twice in sequence; set up side_effect
    mock_http.get.side_effect = [
        _mock_response(search_data),
        _mock_response(autocomplete_data),
    ]

    result = await client.discover_feeds("example")

    assert mock_http.get.call_count == 2

    first_call = mock_http.get.call_args_list[0]
    assert first_call.args == ("/rss_feeds/search_feed",)
    assert first_call.kwargs == {"params": {"address_or_url": "example"}}

    second_call = mock_http.get.call_args_list[1]
    assert second_call.args == ("/rss_feeds/feed_autocomplete",)
    assert second_call.kwargs == {"params": {"term": "example"}}

    assert result == {
        "search": search_data,
        "autocomplete": autocomplete_data,
    }


# ── Lifecycle Tests ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_close():
    """close() calls aclose() on the underlying httpx client and
    sets _client back to None."""
    client, mock_http = await _authenticated_client()

    await client.close()

    mock_http.aclose.assert_called_once()
    assert client._client is None
