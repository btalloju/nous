"""
Unit tests for app.agent.system_prompt.build_system_prompt().
Uses MagicMock for settings objects — no real DB required.
"""
from unittest.mock import MagicMock
from app.agent.system_prompt import build_system_prompt


def _make_settings(**kwargs):
    """Create a MagicMock that mimics a Settings ORM row."""
    s = MagicMock()
    # Default all optional fields to None
    s.display_name = kwargs.get("display_name", None)
    s.about_me = kwargs.get("about_me", None)
    s.health_context = kwargs.get("health_context", None)
    s.goals = kwargs.get("goals", None)
    s.knowledge_mode = kwargs.get("knowledge_mode", "augmented")
    s.personal_memory_enabled = kwargs.get("personal_memory_enabled", True)
    return s


def test_prompt_no_settings():
    """With None settings and no memories the prompt still mentions 'Nous'."""
    prompt = build_system_prompt(None, [], "augmented")
    assert "Nous" in prompt


def test_prompt_with_user_profile():
    """All user-profile fields should appear in the prompt."""
    settings = _make_settings(
        display_name="Alice",
        about_me="software engineer",
        health_context="IBS",
        goals="run 5k",
    )
    prompt = build_system_prompt(settings, [], "augmented")
    assert "Alice" in prompt
    assert "software engineer" in prompt
    assert "IBS" in prompt
    assert "run 5k" in prompt


def test_prompt_strict_mode():
    """Strict knowledge mode must include the word 'STRICT'."""
    settings = _make_settings()
    prompt = build_system_prompt(settings, [], "strict")
    assert "STRICT" in prompt


def test_prompt_augmented_mode():
    """Augmented mode must mention 'AUGMENTED' and 'general knowledge'."""
    settings = _make_settings()
    prompt = build_system_prompt(settings, [], "augmented")
    assert "AUGMENTED" in prompt
    assert "general knowledge" in prompt


def test_prompt_open_mode():
    """Open mode must include the word 'OPEN'."""
    settings = _make_settings()
    prompt = build_system_prompt(settings, [], "open")
    assert "OPEN" in prompt


def test_prompt_injects_memories():
    """Memories with category and content should appear in the prompt."""
    memories = [{"category": "preference", "content": "Prefers low-FODMAP"}]
    prompt = build_system_prompt(None, memories, "augmented")
    assert "[preference]" in prompt
    assert "low-FODMAP" in prompt


def test_prompt_empty_memories():
    """When there are no memories, the 'What you know' section is absent."""
    prompt = build_system_prompt(None, [], "augmented")
    assert "## What you know about the user" not in prompt
