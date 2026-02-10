"""Interest profile persistence for the Attention Offensive Line.

Stores user interests, feedback history, and filtering rules as a local
JSON file. The profile is what allows the LLM layer (Claude, via MCP) to
learn which stories matter to a user over time.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_PROFILE_DIR = os.path.expanduser("~/.newsblur-mcp")
DEFAULT_PROFILE_PATH = os.path.join(DEFAULT_PROFILE_DIR, "profile.json")

_EMPTY_PROFILE: dict = {
    "topics": [],
    "rules": [],
    "feedback": [],
}


class InterestProfile:
    """Manages a user's interest profile on disk."""

    def __init__(self, path: str | None = None):
        self._path = path or os.environ.get(
            "NEWSBLUR_PROFILE_PATH", DEFAULT_PROFILE_PATH
        )
        self._data: dict | None = None

    def _ensure_dir(self) -> None:
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict:
        """Load profile from disk, returning empty profile if none exists."""
        if self._data is not None:
            return self._data
        try:
            with open(self._path) as f:
                self._data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self._data = json.loads(json.dumps(_EMPTY_PROFILE))
        return self._data

    def save(self) -> None:
        """Persist the current profile to disk."""
        if self._data is None:
            return
        self._ensure_dir()
        with open(self._path, "w") as f:
            json.dump(self._data, f, indent=2)

    def get_profile(self) -> dict:
        """Return the full profile dict."""
        return self.load()

    def get_context_prompt(self) -> str:
        """Return a text summary of the profile for inclusion in LLM context.

        This is the key integration point: when the MCP tool fetches stories,
        it also returns this context so Claude knows what the user cares about.
        """
        data = self.load()
        parts = []

        if data["topics"]:
            parts.append("Topics of interest: " + "; ".join(data["topics"]))

        if data["rules"]:
            parts.append("Filtering rules: " + "; ".join(data["rules"]))

        interesting = [
            f for f in data["feedback"] if f["feedback"] == "interesting"
        ]
        not_interesting = [
            f for f in data["feedback"] if f["feedback"] == "not_interesting"
        ]

        if interesting:
            recent = interesting[-10:]
            titles = [f"{f['title']}" for f in recent]
            reasons = [
                f"- {f['title']}: {f.get('reason', 'no reason given')}"
                for f in recent
                if f.get("reason")
            ]
            parts.append(
                "Recently liked stories: " + ", ".join(titles)
            )
            if reasons:
                parts.append("Why they were interesting:\n" + "\n".join(reasons))

        if not_interesting:
            recent = not_interesting[-10:]
            titles = [f"{f['title']}" for f in recent]
            reasons = [
                f"- {f['title']}: {f.get('reason', 'no reason given')}"
                for f in recent
                if f.get("reason")
            ]
            parts.append(
                "Recently disliked stories: " + ", ".join(titles)
            )
            if reasons:
                parts.append("Why they were not interesting:\n" + "\n".join(reasons))

        if not parts:
            return (
                "No interest profile configured yet. Ask the user what topics "
                "they care about and use add_interest to record them."
            )

        return "\n\n".join(parts)

    # ── Topic management ────────────────────────────────────────────

    def add_topic(self, topic: str) -> dict:
        """Add a topic of interest."""
        data = self.load()
        if topic not in data["topics"]:
            data["topics"].append(topic)
            self.save()
        return data

    def remove_topic(self, topic: str) -> dict:
        """Remove a topic of interest."""
        data = self.load()
        data["topics"] = [t for t in data["topics"] if t != topic]
        self.save()
        return data

    # ── Rule management ─────────────────────────────────────────────

    def add_rule(self, rule: str) -> dict:
        """Add a filtering rule (e.g. 'always show security stories')."""
        data = self.load()
        if rule not in data["rules"]:
            data["rules"].append(rule)
            self.save()
        return data

    def remove_rule(self, rule: str) -> dict:
        """Remove a filtering rule."""
        data = self.load()
        data["rules"] = [r for r in data["rules"] if r != rule]
        self.save()
        return data

    # ── Feedback ────────────────────────────────────────────────────

    def record_feedback(
        self,
        story_hash: str,
        title: str,
        feedback: str,
        reason: str | None = None,
    ) -> dict:
        """Record whether a story was interesting or not.

        Args:
            story_hash: The NewsBlur story hash.
            title: Story title for human readability.
            feedback: Either "interesting" or "not_interesting".
            reason: Optional explanation of why.
        """
        if feedback not in ("interesting", "not_interesting"):
            raise ValueError("feedback must be 'interesting' or 'not_interesting'")

        data = self.load()

        # Replace existing feedback for the same story
        data["feedback"] = [
            f for f in data["feedback"] if f["story_hash"] != story_hash
        ]

        entry = {
            "story_hash": story_hash,
            "title": title,
            "feedback": feedback,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if reason:
            entry["reason"] = reason

        data["feedback"].append(entry)
        self.save()
        return entry

    def get_feedback_stats(self) -> dict:
        """Return summary stats of feedback history."""
        data = self.load()
        interesting = sum(
            1 for f in data["feedback"] if f["feedback"] == "interesting"
        )
        not_interesting = sum(
            1 for f in data["feedback"] if f["feedback"] == "not_interesting"
        )
        return {
            "total": len(data["feedback"]),
            "interesting": interesting,
            "not_interesting": not_interesting,
        }

    def clear_feedback(self) -> None:
        """Clear all feedback history."""
        data = self.load()
        data["feedback"] = []
        self.save()
