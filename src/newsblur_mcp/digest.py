"""Daily digest generation and email delivery for the Attention Offensive Line.

Formats filtered stories into a readable digest and optionally delivers
it via SMTP email.
"""

from __future__ import annotations

import os
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def format_digest_text(stories: list[dict], summary: str | None = None) -> str:
    """Format stories into a plain-text daily digest.

    Args:
        stories: List of story dicts (with title, url, authors, date, content,
                 and optionally a 'relevance_note' field added by the LLM).
        summary: Optional overall summary paragraph from the LLM.
    """
    date_str = datetime.now(timezone.utc).strftime("%A, %B %d, %Y")
    lines = [
        f"ATTENTION OFFENSIVE LINE — Daily Briefing",
        f"{date_str}",
        "=" * 50,
        "",
    ]

    if summary:
        lines.append(summary)
        lines.append("")
        lines.append("-" * 50)
        lines.append("")

    for i, story in enumerate(stories, 1):
        lines.append(f"{i}. {story.get('title', 'Untitled')}")
        if story.get("authors"):
            lines.append(f"   By: {story['authors']}")
        if story.get("feed_title"):
            lines.append(f"   Feed: {story['feed_title']}")
        if story.get("url"):
            lines.append(f"   Link: {story['url']}")
        if story.get("relevance_note"):
            lines.append(f"   Why: {story['relevance_note']}")
        if story.get("content"):
            # Show a brief excerpt
            content = story["content"][:300].strip()
            if len(story["content"]) > 300:
                content += "..."
            lines.append(f"   {content}")
        lines.append("")

    lines.append("-" * 50)
    lines.append(f"Total: {len(stories)} stories")
    lines.append("Reply with feedback on any story to improve future filtering.")

    return "\n".join(lines)


def format_digest_html(stories: list[dict], summary: str | None = None) -> str:
    """Format stories into an HTML daily digest suitable for email.

    Args:
        stories: List of story dicts.
        summary: Optional overall summary paragraph from the LLM.
    """
    date_str = datetime.now(timezone.utc).strftime("%A, %B %d, %Y")

    html_parts = [
        "<!DOCTYPE html>",
        "<html><head><meta charset='utf-8'>",
        "<style>",
        "body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', "
        "Roboto, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; "
        "color: #333; }",
        "h1 { color: #1a1a2e; border-bottom: 2px solid #e94560; "
        "padding-bottom: 10px; }",
        ".date { color: #666; font-size: 14px; }",
        ".summary { background: #f8f9fa; padding: 15px; border-radius: 8px; "
        "margin: 15px 0; }",
        ".story { border-left: 3px solid #e94560; padding: 10px 15px; "
        "margin: 15px 0; }",
        ".story h3 { margin: 0 0 5px 0; }",
        ".story h3 a { color: #1a1a2e; text-decoration: none; }",
        ".story h3 a:hover { color: #e94560; }",
        ".meta { color: #666; font-size: 13px; }",
        ".why { color: #e94560; font-style: italic; font-size: 13px; "
        "margin-top: 5px; }",
        ".excerpt { color: #444; font-size: 14px; margin-top: 8px; }",
        ".footer { margin-top: 30px; padding-top: 15px; "
        "border-top: 1px solid #ddd; font-size: 12px; color: #999; }",
        "</style></head><body>",
        "<h1>Attention Offensive Line</h1>",
        f"<p class='date'>{date_str}</p>",
    ]

    if summary:
        html_parts.append(f"<div class='summary'>{summary}</div>")

    for i, story in enumerate(stories, 1):
        title = story.get("title", "Untitled")
        url = story.get("url", "")
        link = f"<a href='{url}'>{title}</a>" if url else title

        html_parts.append("<div class='story'>")
        html_parts.append(f"<h3>{i}. {link}</h3>")

        meta_parts = []
        if story.get("authors"):
            meta_parts.append(story["authors"])
        if story.get("feed_title"):
            meta_parts.append(story["feed_title"])
        if meta_parts:
            html_parts.append(f"<p class='meta'>{' · '.join(meta_parts)}</p>")

        if story.get("relevance_note"):
            html_parts.append(
                f"<p class='why'>→ {story['relevance_note']}</p>"
            )

        if story.get("content"):
            content = story["content"][:300].strip()
            if len(story["content"]) > 300:
                content += "..."
            html_parts.append(f"<p class='excerpt'>{content}</p>")

        html_parts.append("</div>")

    html_parts.append(f"<div class='footer'>")
    html_parts.append(f"<p>{len(stories)} stories selected for you.</p>")
    html_parts.append(
        "<p>Reply with feedback on any story to improve future filtering.</p>"
    )
    html_parts.append("</div></body></html>")

    return "\n".join(html_parts)


def send_digest_email(
    to_address: str,
    stories: list[dict],
    summary: str | None = None,
    subject: str | None = None,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
    smtp_user: str | None = None,
    smtp_password: str | None = None,
    from_address: str | None = None,
) -> str:
    """Send the digest as an email via SMTP.

    SMTP config is read from env vars if not provided:
        SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM

    Returns a status message.
    """
    host = smtp_host or os.environ.get("SMTP_HOST", "")
    port = smtp_port or int(os.environ.get("SMTP_PORT", "587"))
    user = smtp_user or os.environ.get("SMTP_USER", "")
    password = smtp_password or os.environ.get("SMTP_PASSWORD", "")
    sender = from_address or os.environ.get(
        "SMTP_FROM", user or "offensive-line@localhost"
    )

    if not host:
        return (
            "SMTP not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, "
            "and SMTP_PASSWORD environment variables."
        )

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    subject = subject or f"Offensive Line Briefing — {date_str}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_address

    text_body = format_digest_text(stories, summary=summary)
    html_body = format_digest_html(stories, summary=summary)

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        if user and password:
            server.login(user, password)
        server.sendmail(sender, [to_address], msg.as_string())

    return f"Digest sent to {to_address} with {len(stories)} stories."
