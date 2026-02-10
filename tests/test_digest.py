from __future__ import annotations

from unittest.mock import MagicMock, patch

from newsblur_mcp.digest import (
    format_digest_html,
    format_digest_text,
    send_digest_email,
)


SAMPLE_STORIES = [
    {
        "title": "Breaking: AI Advances",
        "authors": "Alice",
        "feed_title": "Tech News",
        "url": "https://example.com/ai",
        "content": "Researchers announced a major breakthrough in AI.",
        "relevance_note": "Matches your interest in machine learning",
    },
    {
        "title": "New Rust Release",
        "authors": "Bob",
        "url": "https://example.com/rust",
        "content": "Rust 2.0 has been released with exciting new features." * 20,
    },
]


# ── Text formatting ─────────────────────────────────────────────────


def test_format_digest_text_header():
    result = format_digest_text(SAMPLE_STORIES)
    assert "ATTENTION OFFENSIVE LINE" in result
    assert "Daily Briefing" in result


def test_format_digest_text_includes_stories():
    result = format_digest_text(SAMPLE_STORIES)
    assert "Breaking: AI Advances" in result
    assert "New Rust Release" in result
    assert "Alice" in result


def test_format_digest_text_includes_relevance_note():
    result = format_digest_text(SAMPLE_STORIES)
    assert "Matches your interest in machine learning" in result


def test_format_digest_text_truncates_content():
    result = format_digest_text(SAMPLE_STORIES)
    # The long Rust content should be truncated
    assert "..." in result


def test_format_digest_text_with_summary():
    result = format_digest_text(SAMPLE_STORIES, summary="Big day for tech.")
    assert "Big day for tech." in result


def test_format_digest_text_story_count():
    result = format_digest_text(SAMPLE_STORIES)
    assert "Total: 2 stories" in result


def test_format_digest_text_empty():
    result = format_digest_text([])
    assert "Total: 0 stories" in result


# ── HTML formatting ─────────────────────────────────────────────────


def test_format_digest_html_structure():
    result = format_digest_html(SAMPLE_STORIES)
    assert "<html>" in result
    assert "Attention Offensive Line" in result
    assert "</html>" in result


def test_format_digest_html_includes_stories():
    result = format_digest_html(SAMPLE_STORIES)
    assert "Breaking: AI Advances" in result
    assert "New Rust Release" in result


def test_format_digest_html_includes_links():
    result = format_digest_html(SAMPLE_STORIES)
    assert "https://example.com/ai" in result
    assert "https://example.com/rust" in result


def test_format_digest_html_includes_relevance():
    result = format_digest_html(SAMPLE_STORIES)
    assert "Matches your interest in machine learning" in result


def test_format_digest_html_with_summary():
    result = format_digest_html(SAMPLE_STORIES, summary="Summary here.")
    assert "Summary here." in result


def test_format_digest_html_story_count():
    result = format_digest_html(SAMPLE_STORIES)
    assert "2 stories" in result


# ── Email sending ───────────────────────────────────────────────────


def test_send_digest_email_no_smtp_config():
    result = send_digest_email(
        to_address="user@example.com",
        stories=SAMPLE_STORIES,
    )
    assert "SMTP not configured" in result


@patch("newsblur_mcp.digest.smtplib.SMTP")
def test_send_digest_email_sends(mock_smtp_class):
    mock_server = MagicMock()
    mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
    mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

    result = send_digest_email(
        to_address="user@example.com",
        stories=SAMPLE_STORIES,
        summary="Today's picks",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="sender@example.com",
        smtp_password="password123",
    )

    assert "Digest sent to user@example.com" in result
    assert "2 stories" in result
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("sender@example.com", "password123")
    mock_server.sendmail.assert_called_once()


@patch("newsblur_mcp.digest.smtplib.SMTP")
def test_send_digest_email_custom_subject(mock_smtp_class):
    mock_server = MagicMock()
    mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
    mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

    send_digest_email(
        to_address="user@example.com",
        stories=SAMPLE_STORIES,
        subject="Custom Subject",
        smtp_host="smtp.example.com",
    )

    # Verify the email was sent (subject is embedded in the MIME message)
    call_args = mock_server.sendmail.call_args
    msg_body = call_args[0][2]
    assert "Custom Subject" in msg_body
