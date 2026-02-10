"""Tests for the Attention Offensive Line MCP tools in server.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from newsblur_mcp.server import (
    add_filter_rule,
    add_interest,
    email_digest,
    generate_digest,
    get_interest_profile,
    get_offensive_line_briefing,
    record_story_feedback,
    remove_filter_rule,
    remove_interest,
)


@pytest.fixture
def mock_client():
    client = AsyncMock()
    with patch("newsblur_mcp.server._get_client", return_value=client):
        yield client


@pytest.fixture
def mock_profile(tmp_path):
    """Provide a fresh InterestProfile backed by a temp file."""
    from newsblur_mcp.profile import InterestProfile

    profile = InterestProfile(path=str(tmp_path / "profile.json"))
    with patch("newsblur_mcp.server._get_profile", return_value=profile):
        yield profile


SAMPLE_RAW_STORIES = [
    {
        "story_title": "AI Breakthrough",
        "story_hash": "h1",
        "story_feed_id": 10,
        "story_authors": "Alice",
        "story_date": "2025-01-15",
        "story_permalink": "https://example.com/ai",
        "read_status": 0,
        "starred": False,
        "story_content": "Researchers made a big discovery.",
    },
    {
        "story_title": "Sports Update",
        "story_hash": "h2",
        "story_feed_id": 20,
        "story_authors": "Bob",
        "story_date": "2025-01-15",
        "story_permalink": "https://example.com/sports",
        "read_status": 0,
        "starred": False,
        "story_content": "The game was exciting.",
    },
]


# ---------------------------------------------------------------------------
# get_offensive_line_briefing
# ---------------------------------------------------------------------------


async def test_briefing_returns_stories_and_context(mock_client, mock_profile):
    mock_client.get_river_stories.return_value = {"stories": SAMPLE_RAW_STORIES}
    mock_profile.add_topic("artificial intelligence")

    result = await get_offensive_line_briefing()

    assert len(result["stories"]) == 2
    assert result["stories"][0]["title"] == "AI Breakthrough"
    assert "artificial intelligence" in result["profile_context"]
    assert "instructions" in result


async def test_briefing_passes_feed_filter(mock_client, mock_profile):
    mock_client.get_river_stories.return_value = {"stories": []}

    await get_offensive_line_briefing(feeds=[10, 20], page=2, max_stories=5)

    mock_client.get_river_stories.assert_awaited_once_with(
        feeds=[10, 20],
        page=2,
        order="newest",
        read_filter="unread",
        include_content=True,
    )


async def test_briefing_respects_max_stories(mock_client, mock_profile):
    # Generate more stories than max
    many_stories = [
        {
            "story_title": f"Story {i}",
            "story_hash": f"h{i}",
            "story_feed_id": 1,
            "story_authors": "X",
            "story_date": "2025-01-01",
            "story_permalink": f"https://example.com/{i}",
            "read_status": 0,
            "starred": False,
            "story_content": "content",
        }
        for i in range(30)
    ]
    mock_client.get_river_stories.return_value = {"stories": many_stories}

    result = await get_offensive_line_briefing(max_stories=5)
    assert len(result["stories"]) == 5


# ---------------------------------------------------------------------------
# record_story_feedback
# ---------------------------------------------------------------------------


async def test_record_feedback(mock_client, mock_profile):
    result = await record_story_feedback(
        story_hash="h1",
        title="AI Breakthrough",
        feedback="interesting",
        reason="Love AI content",
    )

    assert result["recorded"]["story_hash"] == "h1"
    assert result["recorded"]["feedback"] == "interesting"
    assert result["stats"]["interesting"] == 1


async def test_record_feedback_invalid(mock_client, mock_profile):
    result = await record_story_feedback(
        story_hash="h1",
        title="Test",
        feedback="maybe",
    )
    # Should be caught by handle_errors and returned as string
    assert "feedback must be" in result


# ---------------------------------------------------------------------------
# Interest profile tools
# ---------------------------------------------------------------------------


async def test_get_interest_profile(mock_client, mock_profile):
    mock_profile.add_topic("Rust")
    mock_profile.add_rule("Skip ads")

    result = await get_interest_profile()

    assert "Rust" in result["topics"]
    assert "Skip ads" in result["rules"]
    assert "feedback_stats" in result
    assert "profile_context" in result


async def test_add_interest(mock_client, mock_profile):
    result = await add_interest(topic="machine learning")
    assert "machine learning" in result["topics"]


async def test_remove_interest(mock_client, mock_profile):
    mock_profile.add_topic("Rust")
    mock_profile.add_topic("Python")
    result = await remove_interest(topic="Rust")
    assert "Rust" not in result["topics"]
    assert "Python" in result["topics"]


async def test_add_filter_rule(mock_client, mock_profile):
    result = await add_filter_rule(rule="Always show security stories")
    assert "Always show security stories" in result["rules"]


async def test_remove_filter_rule(mock_client, mock_profile):
    mock_profile.add_rule("Skip ads")
    result = await remove_filter_rule(rule="Skip ads")
    assert result["rules"] == []


# ---------------------------------------------------------------------------
# Digest tools
# ---------------------------------------------------------------------------


async def test_generate_digest_text(mock_client, mock_profile):
    mock_client.get_river_stories.return_value = {"stories": SAMPLE_RAW_STORIES}

    result = await generate_digest(format="text")

    assert "ATTENTION OFFENSIVE LINE" in result
    assert "AI Breakthrough" in result


async def test_generate_digest_html(mock_client, mock_profile):
    mock_client.get_river_stories.return_value = {"stories": SAMPLE_RAW_STORIES}

    result = await generate_digest(format="html")

    assert "<html>" in result
    assert "AI Breakthrough" in result


@patch("newsblur_mcp.server.send_digest_email")
async def test_email_digest(mock_send, mock_client, mock_profile):
    mock_send.return_value = "Digest sent to user@example.com with 2 stories."

    result = await email_digest(
        to_address="user@example.com",
        stories=[{"title": "A"}, {"title": "B"}],
        summary="Great day",
    )

    assert "Digest sent" in result
    mock_send.assert_called_once_with(
        to_address="user@example.com",
        stories=[{"title": "A"}, {"title": "B"}],
        summary="Great day",
        subject=None,
    )
