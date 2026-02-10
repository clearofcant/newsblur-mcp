from __future__ import annotations

import json

import pytest

from newsblur_mcp.profile import InterestProfile


@pytest.fixture
def profile(tmp_path):
    """Create an InterestProfile backed by a temp file."""
    path = str(tmp_path / "profile.json")
    return InterestProfile(path=path)


# ── Loading / Saving ────────────────────────────────────────────────


def test_load_returns_empty_profile_when_no_file(profile):
    data = profile.load()
    assert data == {"topics": [], "rules": [], "feedback": []}


def test_save_and_reload(profile):
    profile.add_topic("machine learning")
    # Create a fresh instance pointing at the same file
    profile2 = InterestProfile(path=profile._path)
    data = profile2.load()
    assert "machine learning" in data["topics"]


# ── Topic management ────────────────────────────────────────────────


def test_add_topic(profile):
    result = profile.add_topic("Rust")
    assert "Rust" in result["topics"]


def test_add_topic_no_duplicates(profile):
    profile.add_topic("Rust")
    profile.add_topic("Rust")
    data = profile.load()
    assert data["topics"].count("Rust") == 1


def test_remove_topic(profile):
    profile.add_topic("Rust")
    profile.add_topic("Python")
    result = profile.remove_topic("Rust")
    assert "Rust" not in result["topics"]
    assert "Python" in result["topics"]


def test_remove_topic_nonexistent(profile):
    result = profile.remove_topic("nonexistent")
    assert result["topics"] == []


# ── Rule management ─────────────────────────────────────────────────


def test_add_rule(profile):
    result = profile.add_rule("Always show security stories")
    assert "Always show security stories" in result["rules"]


def test_add_rule_no_duplicates(profile):
    profile.add_rule("Skip sports")
    profile.add_rule("Skip sports")
    data = profile.load()
    assert data["rules"].count("Skip sports") == 1


def test_remove_rule(profile):
    profile.add_rule("Skip sports")
    result = profile.remove_rule("Skip sports")
    assert result["rules"] == []


# ── Feedback ────────────────────────────────────────────────────────


def test_record_feedback_interesting(profile):
    entry = profile.record_feedback(
        story_hash="abc123",
        title="Cool Article",
        feedback="interesting",
        reason="Great technical depth",
    )
    assert entry["story_hash"] == "abc123"
    assert entry["feedback"] == "interesting"
    assert entry["reason"] == "Great technical depth"
    assert "timestamp" in entry


def test_record_feedback_not_interesting(profile):
    entry = profile.record_feedback(
        story_hash="xyz789",
        title="Boring Article",
        feedback="not_interesting",
    )
    assert entry["feedback"] == "not_interesting"
    assert "reason" not in entry


def test_record_feedback_invalid_value(profile):
    with pytest.raises(ValueError, match="feedback must be"):
        profile.record_feedback(
            story_hash="abc",
            title="Test",
            feedback="maybe",
        )


def test_record_feedback_replaces_existing(profile):
    profile.record_feedback("h1", "Article", "interesting")
    profile.record_feedback("h1", "Article", "not_interesting", reason="changed mind")
    data = profile.load()
    matches = [f for f in data["feedback"] if f["story_hash"] == "h1"]
    assert len(matches) == 1
    assert matches[0]["feedback"] == "not_interesting"


def test_get_feedback_stats(profile):
    profile.record_feedback("h1", "A", "interesting")
    profile.record_feedback("h2", "B", "interesting")
    profile.record_feedback("h3", "C", "not_interesting")
    stats = profile.get_feedback_stats()
    assert stats == {"total": 3, "interesting": 2, "not_interesting": 1}


def test_clear_feedback(profile):
    profile.record_feedback("h1", "A", "interesting")
    profile.clear_feedback()
    stats = profile.get_feedback_stats()
    assert stats["total"] == 0


# ── Context prompt ──────────────────────────────────────────────────


def test_get_context_prompt_empty(profile):
    prompt = profile.get_context_prompt()
    assert "No interest profile" in prompt


def test_get_context_prompt_with_topics(profile):
    profile.add_topic("machine learning")
    profile.add_topic("security")
    prompt = profile.get_context_prompt()
    assert "machine learning" in prompt
    assert "security" in prompt
    assert "Topics of interest" in prompt


def test_get_context_prompt_with_feedback(profile):
    profile.record_feedback("h1", "Great ML Paper", "interesting", reason="novel approach")
    profile.record_feedback("h2", "Boring Ad", "not_interesting")
    prompt = profile.get_context_prompt()
    assert "Great ML Paper" in prompt
    assert "Boring Ad" in prompt
    assert "novel approach" in prompt


def test_get_context_prompt_with_rules(profile):
    profile.add_rule("Always show security stories")
    prompt = profile.get_context_prompt()
    assert "Always show security stories" in prompt
    assert "Filtering rules" in prompt
