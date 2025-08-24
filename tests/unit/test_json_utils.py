"""Tests for JSON utilities."""

import pytest
from pydantic import ValidationError

from claude_hooks.core.events import (
    BaseEventPayload,
    NotificationPayload,
    PostToolUsePayload,
    PreToolUsePayload,
    SessionStartPayload,
)
from claude_hooks.utils.json_utils import parse_event_payload


class TestParseEventPayload:
    """Tests for parse_event_payload function."""

    def test_parse_pre_tool_use_event(self):
        """Test parsing PreToolUse events."""
        raw_data = {
            "session_id": "test_123",
            "transcript_path": "/tmp/test.jsonl",
            "cwd": "/project",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
        }

        payload = parse_event_payload("PreToolUse", raw_data)

        assert isinstance(payload, PreToolUsePayload)
        assert payload.session_id == "test_123"
        assert payload.tool_name == "Bash"
        assert payload.tool_input == {"command": "ls -la"}

    def test_parse_post_tool_use_event(self):
        """Test parsing PostToolUse events."""
        raw_data = {
            "session_id": "test_123",
            "transcript_path": "/tmp/test.jsonl",
            "cwd": "/project",
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "tool_response": {"output": "file1.txt", "success": True},
        }

        payload = parse_event_payload("PostToolUse", raw_data)

        assert isinstance(payload, PostToolUsePayload)
        assert payload.session_id == "test_123"
        assert payload.tool_name == "Bash"
        assert payload.tool_response == {"output": "file1.txt", "success": True}

    def test_parse_notification_event(self):
        """Test parsing Notification events."""
        raw_data = {
            "session_id": "test_123",
            "transcript_path": "/tmp/test.jsonl",
            "cwd": "/project",
            "hook_event_name": "Notification",
            "message": "Task completed",
            "title": "Claude Code",
        }

        payload = parse_event_payload("Notification", raw_data)

        assert isinstance(payload, NotificationPayload)
        assert payload.session_id == "test_123"
        assert payload.message == "Task completed"
        assert payload.title == "Claude Code"

    def test_parse_session_start_event(self):
        """Test parsing SessionStart events."""
        raw_data = {
            "session_id": "test_456",
            "transcript_path": "/tmp/test.jsonl",
            "cwd": "/project",
            "hook_event_name": "SessionStart",
            "source": "startup",
        }

        payload = parse_event_payload("SessionStart", raw_data)

        assert isinstance(payload, SessionStartPayload)
        assert payload.session_id == "test_456"
        assert payload.source == "startup"

    def test_parse_unknown_event_type(self):
        """Test parsing unknown event types."""
        raw_data = {"session_id": "test_123", "transcript_path": "/tmp/test.jsonl", "hook_event_name": "UnknownEvent"}

        payload = parse_event_payload("UnknownEvent", raw_data)

        assert isinstance(payload, BaseEventPayload)
        assert payload.session_id == "test_123"
        assert payload.hook_event_name == "UnknownEvent"

    def test_parse_with_sample_events(self, sample_events):
        """Test parsing with sample event fixtures."""
        # Test PreToolUse
        payload = parse_event_payload("PreToolUse", sample_events["pre_tool_use_event"])
        assert isinstance(payload, PreToolUsePayload)
        assert payload.tool_name == "Bash"

        # Test PostToolUse
        payload = parse_event_payload("PostToolUse", sample_events["post_tool_use_event"])
        assert isinstance(payload, PostToolUsePayload)
        assert payload.tool_name == "Bash"
        assert "output" in payload.tool_response

        # Test Notification
        payload = parse_event_payload("Notification", sample_events["notification_event"])
        assert isinstance(payload, NotificationPayload)
        assert payload.message == "Task completed successfully"

        # Test SessionStart
        payload = parse_event_payload("SessionStart", sample_events["session_start_event"])
        assert isinstance(payload, SessionStartPayload)
        assert payload.source == "startup"

    def test_parse_invalid_data(self):
        """Test parsing with invalid data."""
        # Missing required fields
        with pytest.raises(ValidationError):
            parse_event_payload("PreToolUse", {"session_id": "test"})

        # Invalid field values
        with pytest.raises(ValidationError):
            parse_event_payload(
                "SessionStart",
                {
                    "session_id": "test_123",
                    "transcript_path": "/tmp/test.jsonl",
                    "hook_event_name": "SessionStart",
                    "source": "invalid_source",
                },
            )
