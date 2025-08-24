"""JSON parsing utilities for Claude Hooks."""

from typing import Any

from claude_hooks.core.events import (
    BaseEventPayload,
    NotificationPayload,
    PostToolUsePayload,
    PreToolUsePayload,
    SessionStartPayload,
)

# Type alias for all event payload types
EventPayload = PreToolUsePayload | PostToolUsePayload | NotificationPayload | SessionStartPayload | BaseEventPayload


def parse_event_payload(event_type: str, raw_data: dict[str, Any]) -> EventPayload:
    """Parse raw JSON data into appropriate event payload.

    Args:
        event_type: Type of the event (e.g., "PreToolUse", "PostToolUse")
        raw_data: Raw JSON data from Claude hook

    Returns:
        Parsed event payload of the appropriate type

    Raises:
        ValueError: If event type is not recognized
        ValidationError: If raw data doesn't match the expected schema

    Example:
        ```python
        raw_data = {
            "session_id": "test_123",
            "transcript_path": "/tmp/test.jsonl",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"}
        }
        payload = parse_event_payload("PreToolUse", raw_data)
        assert isinstance(payload, PreToolUsePayload)
        ```
    """
    if event_type == "PreToolUse":
        return PreToolUsePayload(**raw_data)
    elif event_type == "PostToolUse":
        return PostToolUsePayload(**raw_data)
    elif event_type == "Notification":
        return NotificationPayload(**raw_data)
    elif event_type == "SessionStart":
        return SessionStartPayload(**raw_data)
    else:
        # Fallback to base payload for unknown event types
        return BaseEventPayload(**raw_data)
