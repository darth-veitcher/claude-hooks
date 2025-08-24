"""Tests for event models."""

import json
import time

import pytest
from pydantic import ValidationError

from claude_hooks.core.events import (
    BaseEventPayload,
    ClaudeEvent,
    NotificationPayload,
    PostToolUsePayload,
    PreToolUsePayload,
    SessionStartPayload,
)


class TestBaseEventPayload:
    """Tests for BaseEventPayload."""

    def test_base_payload_creation(self):
        """Test creating base event payload."""
        payload = BaseEventPayload(
            session_id="test_123", transcript_path="/tmp/test.jsonl", cwd="/project", hook_event_name="TestEvent"
        )

        assert payload.session_id == "test_123"
        assert payload.transcript_path == "/tmp/test.jsonl"
        assert payload.cwd == "/project"
        assert payload.hook_event_name == "TestEvent"

    def test_base_payload_defaults(self):
        """Test base payload with defaults."""
        payload = BaseEventPayload(
            session_id="test_123", transcript_path="/tmp/test.jsonl", hook_event_name="TestEvent"
        )

        assert payload.cwd == ""

    def test_base_payload_validation(self):
        """Test base payload validation."""
        # Missing required field
        with pytest.raises(ValidationError):
            BaseEventPayload(transcript_path="/tmp/test.jsonl", hook_event_name="TestEvent")

    def test_base_payload_serialization(self):
        """Test base payload serialization."""
        payload = BaseEventPayload(
            session_id="test_123", transcript_path="/tmp/test.jsonl", cwd="/project", hook_event_name="TestEvent"
        )

        data = payload.model_dump()
        assert data["session_id"] == "test_123"
        assert data["transcript_path"] == "/tmp/test.jsonl"
        assert data["cwd"] == "/project"
        assert data["hook_event_name"] == "TestEvent"


class TestPreToolUsePayload:
    """Tests for PreToolUsePayload."""

    def test_pre_tool_use_payload_creation(self):
        """Test creating PreToolUse payload."""
        payload = PreToolUsePayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
        )

        assert payload.session_id == "test_123"
        assert payload.tool_name == "Bash"
        assert payload.tool_input == {"command": "ls -la"}

    def test_pre_tool_use_payload_validation(self):
        """Test PreToolUse payload validation."""
        # Missing tool_name
        with pytest.raises(ValidationError):
            PreToolUsePayload(
                session_id="test_123",
                transcript_path="/tmp/test.jsonl",
                hook_event_name="PreToolUse",
                tool_input={"command": "ls -la"},
            )

        # Missing tool_input
        with pytest.raises(ValidationError):
            PreToolUsePayload(
                session_id="test_123", transcript_path="/tmp/test.jsonl", hook_event_name="PreToolUse", tool_name="Bash"
            )


class TestPostToolUsePayload:
    """Tests for PostToolUsePayload."""

    def test_post_tool_use_payload_creation(self):
        """Test creating PostToolUse payload."""
        payload = PostToolUsePayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PostToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
            tool_response={"output": "file1.txt\nfile2.txt", "success": True},
        )

        assert payload.session_id == "test_123"
        assert payload.tool_name == "Bash"
        assert payload.tool_input == {"command": "ls -la"}
        assert payload.tool_response == {"output": "file1.txt\nfile2.txt", "success": True}

    def test_post_tool_use_payload_validation(self):
        """Test PostToolUse payload validation."""
        # Missing tool_response
        with pytest.raises(ValidationError):
            PostToolUsePayload(
                session_id="test_123",
                transcript_path="/tmp/test.jsonl",
                hook_event_name="PostToolUse",
                tool_name="Bash",
                tool_input={"command": "ls -la"},
            )


class TestNotificationPayload:
    """Tests for NotificationPayload."""

    def test_notification_payload_creation(self):
        """Test creating Notification payload."""
        payload = NotificationPayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="Notification",
            message="Task completed",
            title="Claude Code",
        )

        assert payload.session_id == "test_123"
        assert payload.message == "Task completed"
        assert payload.title == "Claude Code"

    def test_notification_payload_defaults(self):
        """Test Notification payload with defaults."""
        payload = NotificationPayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            hook_event_name="Notification",
            message="Task completed",
        )

        assert payload.title == "Claude Code"

    def test_notification_payload_validation(self):
        """Test Notification payload validation."""
        # Missing message
        with pytest.raises(ValidationError):
            NotificationPayload(
                session_id="test_123", transcript_path="/tmp/test.jsonl", hook_event_name="Notification"
            )


class TestSessionStartPayload:
    """Tests for SessionStartPayload."""

    def test_session_start_payload_creation(self):
        """Test creating SessionStart payload."""
        payload = SessionStartPayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="SessionStart",
            source="startup",
        )

        assert payload.session_id == "test_123"
        assert payload.source == "startup"

    def test_session_start_payload_validation(self):
        """Test SessionStart payload validation."""
        # Invalid source
        with pytest.raises(ValidationError):
            SessionStartPayload(
                session_id="test_123",
                transcript_path="/tmp/test.jsonl",
                hook_event_name="SessionStart",
                source="invalid",
            )

        # Valid sources
        for source in ["startup", "resume", "clear"]:
            payload = SessionStartPayload(
                session_id="test_123", transcript_path="/tmp/test.jsonl", hook_event_name="SessionStart", source=source
            )
            assert payload.source == source


class TestClaudeEvent:
    """Tests for ClaudeEvent wrapper."""

    def test_claude_event_creation(self):
        """Test creating Claude event."""
        payload = PreToolUsePayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
        )

        raw_data = {"session_id": "test_123", "tool_name": "Bash"}

        event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload=raw_data)

        assert event.event_type == "PreToolUse"
        assert isinstance(event.payload, PreToolUsePayload)
        assert event.raw_payload == raw_data
        assert event.event_id.startswith("evt_")
        assert len(event.event_id) == 16  # "evt_" + 12 char hex
        assert isinstance(event.timestamp, float)

    def test_claude_event_default_values(self):
        """Test Claude event with default values."""
        payload = NotificationPayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            hook_event_name="Notification",
            message="Test message",
        )

        before_time = time.time()
        event = ClaudeEvent(event_type="Notification", payload=payload, raw_payload={})
        after_time = time.time()

        # Check timestamp is reasonable
        assert before_time <= event.timestamp <= after_time

        # Check event_id format
        assert event.event_id.startswith("evt_")
        assert len(event.event_id) == 16

    def test_claude_event_serialization(self):
        """Test Claude event serialization."""
        payload = PreToolUsePayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
        )

        event = ClaudeEvent(
            event_id="evt_test123456",
            timestamp=1692800000.0,
            event_type="PreToolUse",
            payload=payload,
            raw_payload={"raw": "data"},
        )

        data = event.model_dump()

        assert data["event_id"] == "evt_test123456"
        assert data["timestamp"] == 1692800000.0
        assert data["event_type"] == "PreToolUse"
        assert "payload" in data
        assert data["raw_payload"] == {"raw": "data"}

    def test_claude_event_validation(self):
        """Test Claude event validation."""
        payload = PreToolUsePayload(
            session_id="test_123",
            transcript_path="/tmp/test.jsonl",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
        )

        # Missing event_type
        with pytest.raises(ValidationError):
            ClaudeEvent(payload=payload, raw_payload={})

        # Missing payload
        with pytest.raises(ValidationError):
            ClaudeEvent(event_type="PreToolUse", raw_payload={})

        # Missing raw_payload
        with pytest.raises(ValidationError):
            ClaudeEvent(event_type="PreToolUse", payload=payload)


class TestEventIntegration:
    """Integration tests for event models."""

    def test_event_json_roundtrip(self, sample_events):
        """Test serializing and deserializing events."""
        # Test with sample PreToolUse event
        from claude_hooks.utils.json_utils import parse_event_payload

        raw_data = sample_events["pre_tool_use_event"]
        payload = parse_event_payload("PreToolUse", raw_data)

        event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload=raw_data)

        # Serialize to JSON
        json_data = event.model_dump_json()
        parsed_data = json.loads(json_data)

        # Verify structure
        assert parsed_data["event_type"] == "PreToolUse"
        assert "payload" in parsed_data
        assert "raw_payload" in parsed_data
        assert parsed_data["payload"]["tool_name"] == "Bash"
