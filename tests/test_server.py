from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from newsblur_mcp.server import (
    _format_stories,
    add_feed,
    get_feed_stories,
    get_feeds,
    mark_stories_read,
    search_stories,
    star_story,
)


@pytest.fixture
def mock_client():
    client = AsyncMock()
    with patch("newsblur_mcp.server._get_client", return_value=client):
        yield client


# ---------------------------------------------------------------------------
# _format_stories
# ---------------------------------------------------------------------------


def test_format_stories():
    raw = [
        {
            "story_title": "Hello World",
            "story_hash": "abc123",
            "story_feed_id": 42,
            "story_authors": "Alice",
            "story_date": "2025-01-01",
            "story_permalink": "https://example.com/hello",
            "read_status": 1,
            "starred": True,
            "story_content": "short content",
        }
    ]
    result = _format_stories(raw)
    assert len(result) == 1
    story = result[0]
    assert story["title"] == "Hello World"
    assert story["story_hash"] == "abc123"
    assert story["feed_id"] == 42
    assert story["authors"] == "Alice"
    assert story["date"] == "2025-01-01"
    assert story["url"] == "https://example.com/hello"
    assert story["read"] is True
    assert story["starred"] is True
    assert story["content"] == "short content"


def test_format_stories_truncates_long_content():
    long_content = "x" * 600
    raw = [{"story_content": long_content}]
    result = _format_stories(raw)
    assert len(result[0]["content"]) == 503  # 500 + "..."
    assert result[0]["content"].endswith("...")


# ---------------------------------------------------------------------------
# get_feeds
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_feeds(mock_client):
    mock_client.get_feeds.return_value = {
        "feeds": {"1": {"feed_title": "Test Feed"}},
        "folders": [{"name": "Tech"}],
        "extra_key": "should be excluded",
    }
    result = await get_feeds()
    assert set(result.keys()) == {"feeds", "folders"}
    assert result["feeds"] == {"1": {"feed_title": "Test Feed"}}
    assert result["folders"] == [{"name": "Tech"}]


# ---------------------------------------------------------------------------
# get_feed_stories
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_feed_stories(mock_client):
    mock_client.get_feed_stories.return_value = {
        "stories": [
            {
                "story_title": "Article One",
                "story_hash": "h1",
                "story_feed_id": 10,
                "story_authors": "Bob",
                "story_date": "2025-03-15",
                "story_permalink": "https://example.com/1",
                "read_status": 0,
                "starred": False,
                "story_content": "<p>Body text</p>",
            }
        ]
    }
    result = await get_feed_stories(feed_id=10)
    assert len(result) == 1
    assert result[0]["title"] == "Article One"
    assert result[0]["read"] is False
    mock_client.get_feed_stories.assert_awaited_once_with(
        feed_id=10, page=1, order="newest", read_filter="all", include_content=True
    )


# ---------------------------------------------------------------------------
# search_stories
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_stories(mock_client):
    mock_client.search_stories.return_value = {
        "stories": [
            {
                "story_title": "Found It",
                "story_hash": "s1",
                "story_feed_id": 5,
                "story_authors": "Carol",
                "story_date": "2025-06-01",
                "story_permalink": "https://example.com/found",
                "read_status": 1,
                "starred": False,
                "story_content": "matching content",
            }
        ]
    }
    result = await search_stories(query="test")
    assert len(result) == 1
    assert result[0]["title"] == "Found It"
    mock_client.search_stories.assert_awaited_once_with(query="test", feed_id=None)


# ---------------------------------------------------------------------------
# mark_stories_read
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mark_stories_read(mock_client):
    mock_client.mark_stories_read.return_value = {"result": "ok"}
    result = await mark_stories_read(story_hashes=["h1", "h2"])
    assert result == {"result": "ok"}
    mock_client.mark_stories_read.assert_awaited_once_with(story_hashes=["h1", "h2"])


# ---------------------------------------------------------------------------
# star_story
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_star_story(mock_client):
    mock_client.star_story.return_value = {"result": "ok"}
    result = await star_story(story_hash="abc", user_tags=["tech", "ai"])
    assert result == {"result": "ok"}
    mock_client.star_story.assert_awaited_once_with(
        story_hash="abc", user_tags=["tech", "ai"]
    )


# ---------------------------------------------------------------------------
# add_feed
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_add_feed(mock_client):
    mock_client.add_feed.return_value = {"result": "ok", "feed": {"id": 99}}
    result = await add_feed(url="https://example.com/feed.xml", folder="News")
    assert result["feed"]["id"] == 99
    mock_client.add_feed.assert_awaited_once_with(
        url="https://example.com/feed.xml", folder="News"
    )


# ---------------------------------------------------------------------------
# Error handling via the handle_errors decorator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_handle_errors_http_error(mock_client):
    response = httpx.Response(403, text="Forbidden")
    mock_client.get_feeds.side_effect = httpx.HTTPStatusError(
        "error", request=httpx.Request("GET", "http://test"), response=response
    )
    result = await get_feeds()
    assert "403" in result
    assert "Forbidden" in result


@pytest.mark.asyncio
async def test_handle_errors_connect_error(mock_client):
    mock_client.get_feeds.side_effect = httpx.ConnectError("connection refused")
    result = await get_feeds()
    assert "Could not connect" in result


@pytest.mark.asyncio
async def test_handle_errors_value_error(mock_client):
    mock_client.get_feeds.side_effect = ValueError("missing session cookie")
    result = await get_feeds()
    assert "missing session cookie" in result
