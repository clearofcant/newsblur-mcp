from __future__ import annotations

import functools
import os

import httpx
from mcp.server.fastmcp import FastMCP

from newsblur_mcp.client import NewsBlurClient
from newsblur_mcp.digest import format_digest_html, format_digest_text, send_digest_email
from newsblur_mcp.profile import InterestProfile

mcp = FastMCP("newsblur")

_client: NewsBlurClient | None = None
_profile: InterestProfile | None = None


def _get_client() -> NewsBlurClient:
    """Return the shared NewsBlurClient, creating it on first call."""
    global _client
    if _client is None:
        _client = NewsBlurClient(
            session_id=os.environ.get("NEWSBLUR_SESSIONID"),
            username=os.environ.get("NEWSBLUR_USERNAME"),
            password=os.environ.get("NEWSBLUR_PASSWORD"),
        )
    return _client


def _get_profile() -> InterestProfile:
    """Return the shared InterestProfile, creating it on first call."""
    global _profile
    if _profile is None:
        _profile = InterestProfile()
    return _profile


def handle_errors(fn):
    """Decorator that catches common errors and returns user-friendly messages."""

    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except httpx.HTTPStatusError as e:
            return f"NewsBlur API error: {e.response.status_code} - {e.response.text}"
        except httpx.ConnectError:
            return "Could not connect to NewsBlur. Check your network connection."
        except ValueError as e:
            return str(e)

    return wrapper


def _format_stories(stories: list[dict]) -> list[dict]:
    """Condense raw story dicts into a smaller, consistent shape."""
    formatted = []
    for s in stories:
        content = s.get("story_content", "")
        if len(content) > 500:
            content = content[:500] + "..."
        formatted.append(
            {
                "title": s.get("story_title"),
                "story_hash": s.get("story_hash"),
                "feed_id": s.get("story_feed_id"),
                "authors": s.get("story_authors"),
                "date": s.get("story_date"),
                "url": s.get("story_permalink"),
                "read": bool(s.get("read_status")),
                "starred": bool(s.get("starred", False)),
                "content": content,
            }
        )
    return formatted


# ---------------------------------------------------------------------------
# Reading tools
# ---------------------------------------------------------------------------


@mcp.tool()
@handle_errors
async def get_feeds() -> dict:
    """List all subscribed feeds and folders."""
    client = _get_client()
    result = await client.get_feeds()
    return {"feeds": result.get("feeds"), "folders": result.get("folders")}


@mcp.tool()
@handle_errors
async def get_feed_stories(
    feed_id: int,
    page: int = 1,
    order: str = "newest",
    read_filter: str = "all",
    include_content: bool = True,
) -> list[dict]:
    """Fetch stories from a single feed."""
    client = _get_client()
    result = await client.get_feed_stories(
        feed_id=feed_id,
        page=page,
        order=order,
        read_filter=read_filter,
        include_content=include_content,
    )
    return _format_stories(result["stories"])


@mcp.tool()
@handle_errors
async def get_river_stories(
    feeds: list[int] | None = None,
    page: int = 1,
    order: str = "newest",
    read_filter: str = "all",
    include_content: bool = True,
) -> list[dict]:
    """Fetch stories from multiple feeds (river view)."""
    client = _get_client()
    result = await client.get_river_stories(
        feeds=feeds,
        page=page,
        order=order,
        read_filter=read_filter,
        include_content=include_content,
    )
    return _format_stories(result["stories"])


@mcp.tool()
@handle_errors
async def get_starred_stories(
    page: int = 1,
    tag: str | None = None,
) -> list[dict]:
    """Fetch starred/saved stories, optionally filtered by tag."""
    client = _get_client()
    result = await client.get_starred_stories(page=page, tag=tag)
    return _format_stories(result["stories"])


@mcp.tool()
@handle_errors
async def get_unread_story_hashes(
    feed_ids: list[int] | None = None,
) -> dict:
    """Get hashes of all unread stories, optionally filtered by feed."""
    client = _get_client()
    return await client.get_unread_story_hashes(feed_ids=feed_ids)


@mcp.tool()
@handle_errors
async def get_original_text(story_hash: str) -> dict:
    """Fetch the original full-text content of a story."""
    client = _get_client()
    return await client.get_original_text(story_hash=story_hash)


@mcp.tool()
@handle_errors
async def search_stories(
    query: str,
    feed_id: int | None = None,
) -> list[dict]:
    """Search stories by keyword, optionally within a specific feed."""
    client = _get_client()
    result = await client.search_stories(query=query, feed_id=feed_id)
    return _format_stories(result["stories"])


# ---------------------------------------------------------------------------
# Story action tools
# ---------------------------------------------------------------------------


@mcp.tool()
@handle_errors
async def mark_stories_read(story_hashes: list[str]) -> dict:
    """Mark one or more stories as read."""
    client = _get_client()
    return await client.mark_stories_read(story_hashes=story_hashes)


@mcp.tool()
@handle_errors
async def mark_story_unread(story_hash: str) -> dict:
    """Mark a single story as unread."""
    client = _get_client()
    return await client.mark_story_unread(story_hash=story_hash)


@mcp.tool()
@handle_errors
async def star_story(
    story_hash: str,
    user_tags: list[str] | None = None,
) -> dict:
    """Star (save) a story, optionally adding tags."""
    client = _get_client()
    return await client.star_story(story_hash=story_hash, user_tags=user_tags)


@mcp.tool()
@handle_errors
async def unstar_story(story_hash: str) -> dict:
    """Remove the star from a saved story."""
    client = _get_client()
    return await client.unstar_story(story_hash=story_hash)


@mcp.tool()
@handle_errors
async def mark_feed_read(feed_id: int) -> dict:
    """Mark every story in a feed as read."""
    client = _get_client()
    return await client.mark_feed_read(feed_id=feed_id)


@mcp.tool()
@handle_errors
async def mark_all_read(days: int | None = None) -> dict:
    """Mark all stories as read, optionally only those older than N days."""
    client = _get_client()
    return await client.mark_all_read(days=days)


# ---------------------------------------------------------------------------
# Feed management tools
# ---------------------------------------------------------------------------


@mcp.tool()
@handle_errors
async def add_feed(url: str, folder: str | None = None) -> dict:
    """Subscribe to a new feed by URL."""
    client = _get_client()
    return await client.add_feed(url=url, folder=folder)


@mcp.tool()
@handle_errors
async def delete_feed(feed_id: int, folder: str | None = None) -> dict:
    """Unsubscribe from a feed."""
    client = _get_client()
    return await client.delete_feed(feed_id=feed_id, folder=folder)


@mcp.tool()
@handle_errors
async def rename_feed(feed_id: int, title: str) -> dict:
    """Rename a feed."""
    client = _get_client()
    return await client.rename_feed(feed_id=feed_id, title=title)


@mcp.tool()
@handle_errors
async def move_feed(feed_id: int, from_folder: str, to_folder: str) -> dict:
    """Move a feed from one folder to another."""
    client = _get_client()
    return await client.move_feed(
        feed_id=feed_id, from_folder=from_folder, to_folder=to_folder
    )


@mcp.tool()
@handle_errors
async def discover_feeds(query: str) -> dict:
    """Search for new feeds by URL or keyword."""
    client = _get_client()
    return await client.discover_feeds(query=query)


# ---------------------------------------------------------------------------
# Folder management tools
# ---------------------------------------------------------------------------


@mcp.tool()
@handle_errors
async def add_folder(folder_name: str, parent_folder: str = "") -> dict:
    """Create a new folder for organizing feeds."""
    client = _get_client()
    return await client.add_folder(folder_name=folder_name, parent_folder=parent_folder)


@mcp.tool()
@handle_errors
async def delete_folder(folder_name: str, parent_folder: str = "") -> dict:
    """Delete a folder."""
    client = _get_client()
    return await client.delete_folder(
        folder_name=folder_name, parent_folder=parent_folder
    )


@mcp.tool()
@handle_errors
async def rename_folder(
    folder_name: str, new_name: str, parent_folder: str = ""
) -> dict:
    """Rename an existing folder."""
    client = _get_client()
    return await client.rename_folder(
        folder_name=folder_name, new_name=new_name, parent_folder=parent_folder
    )


@mcp.tool()
@handle_errors
async def move_folder(folder_name: str, from_folder: str, to_folder: str) -> dict:
    """Move a folder from one parent folder to another."""
    client = _get_client()
    return await client.move_folder(
        folder_name=folder_name, from_folder=from_folder, to_folder=to_folder
    )


# ---------------------------------------------------------------------------
# Attention Offensive Line tools
# ---------------------------------------------------------------------------


@mcp.tool()
@handle_errors
async def get_offensive_line_briefing(
    feeds: list[int] | None = None,
    page: int = 1,
    max_stories: int = 25,
) -> dict:
    """Fetch unread stories together with the user's interest profile context.

    This is the primary Offensive Line tool. It returns:
    - stories: a list of unread stories (use the interest profile to filter)
    - profile_context: text describing the user's interests, likes, and dislikes
    - instructions: guidance for how to filter and present the stories

    The LLM should use profile_context to decide which stories are high-signal,
    then present only those to the user with brief explanations of why each
    was selected. Stories that don't match should be silently skipped.
    """
    client = _get_client()
    profile = _get_profile()

    result = await client.get_river_stories(
        feeds=feeds,
        page=page,
        order="newest",
        read_filter="unread",
        include_content=True,
    )

    stories = _format_stories(result["stories"])[:max_stories]
    context = profile.get_context_prompt()

    return {
        "stories": stories,
        "profile_context": context,
        "instructions": (
            "You are the Attention Offensive Line. Your job is to protect the "
            "user's attention by filtering these stories. Using the profile_context, "
            "select only the stories the user would find genuinely interesting or "
            "important. For each selected story, add a brief 'relevance_note' "
            "explaining why it was chosen. Present the filtered list to the user. "
            "If the profile is empty, ask the user what topics they care about."
        ),
    }


@mcp.tool()
@handle_errors
async def record_story_feedback(
    story_hash: str,
    title: str,
    feedback: str,
    reason: str | None = None,
) -> dict:
    """Record whether a story was interesting or not interesting.

    This feedback trains the Offensive Line over time. Call this when the
    user indicates they liked or disliked a story.

    Args:
        story_hash: The NewsBlur story hash.
        title: Story title.
        feedback: Either "interesting" or "not_interesting".
        reason: Optional explanation for why.
    """
    profile = _get_profile()
    entry = profile.record_feedback(
        story_hash=story_hash,
        title=title,
        feedback=feedback,
        reason=reason,
    )
    stats = profile.get_feedback_stats()
    return {"recorded": entry, "stats": stats}


@mcp.tool()
@handle_errors
async def get_interest_profile() -> dict:
    """View the current interest profile (topics, rules, feedback stats)."""
    profile = _get_profile()
    data = profile.get_profile()
    stats = profile.get_feedback_stats()
    return {
        "topics": data["topics"],
        "rules": data["rules"],
        "feedback_stats": stats,
        "profile_context": profile.get_context_prompt(),
    }


@mcp.tool()
@handle_errors
async def add_interest(topic: str) -> dict:
    """Add a topic of interest to the Offensive Line profile.

    Examples: "machine learning research", "Rust programming language",
    "startup fundraising", "climate tech", "basketball analytics"
    """
    profile = _get_profile()
    data = profile.add_topic(topic)
    return {"topics": data["topics"]}


@mcp.tool()
@handle_errors
async def remove_interest(topic: str) -> dict:
    """Remove a topic from the interest profile."""
    profile = _get_profile()
    data = profile.remove_topic(topic)
    return {"topics": data["topics"]}


@mcp.tool()
@handle_errors
async def add_filter_rule(rule: str) -> dict:
    """Add an explicit filtering rule for the Offensive Line.

    Rules are natural-language instructions the LLM will follow when filtering.
    Examples:
    - "Always show stories about security vulnerabilities"
    - "Skip opinion pieces about politics"
    - "Prioritize stories with code examples"
    - "Include anything from Simon Willison"
    """
    profile = _get_profile()
    data = profile.add_rule(rule)
    return {"rules": data["rules"]}


@mcp.tool()
@handle_errors
async def remove_filter_rule(rule: str) -> dict:
    """Remove a filtering rule from the Offensive Line profile."""
    profile = _get_profile()
    data = profile.remove_rule(rule)
    return {"rules": data["rules"]}


@mcp.tool()
@handle_errors
async def generate_digest(
    feeds: list[int] | None = None,
    max_stories: int = 15,
    format: str = "text",
) -> str:
    """Generate a daily digest of top stories based on the interest profile.

    The LLM should call get_offensive_line_briefing first, filter the stories,
    then call this tool with the filtered stories to format them. However,
    this tool can also be called directly — it will fetch and return raw
    stories for the LLM to filter and then re-call with curated results.

    Args:
        feeds: Optional list of feed IDs to include.
        max_stories: Maximum stories to include in digest.
        format: "text" or "html".
    """
    client = _get_client()
    result = await client.get_river_stories(
        feeds=feeds,
        page=1,
        order="newest",
        read_filter="unread",
        include_content=True,
    )

    stories = _format_stories(result["stories"])[:max_stories]
    profile = _get_profile()
    context = profile.get_context_prompt()

    if format == "html":
        return format_digest_html(stories)
    return format_digest_text(stories)


@mcp.tool()
@handle_errors
async def email_digest(
    to_address: str,
    stories: list[dict],
    summary: str | None = None,
    subject: str | None = None,
) -> str:
    """Email a curated digest of stories.

    The LLM should filter stories first using get_offensive_line_briefing,
    then pass the curated list here for delivery.

    Requires SMTP configuration via environment variables:
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM

    Args:
        to_address: Recipient email address.
        stories: The curated list of story dicts to include.
        summary: Optional summary paragraph to lead the digest.
        subject: Optional custom email subject line.
    """
    return send_digest_email(
        to_address=to_address,
        stories=stories,
        summary=summary,
        subject=subject,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    mcp.run()
