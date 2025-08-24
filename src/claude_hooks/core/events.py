"""Event models for Claude Hooks Framework using Pydantic v2."""

import time
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class BaseEventPayload(BaseModel):
    """Base payload for all Claude events.

    This base class contains the common fields that all Claude Code
    hook events share, such as session information and file paths.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="forbid",
    )

    session_id: str = Field(..., description="Unique identifier for the Claude session")
    transcript_path: str = Field(..., description="Path to the transcript file for this session")
    cwd: str = Field(default="", description="Current working directory when event occurred")
    hook_event_name: str = Field(..., description="Name of the Claude hook that triggered this event")


class PreToolUsePayload(BaseEventPayload):
    """Payload for PreToolUse events.

    Captured when Claude is about to use a tool but before
    the tool has been executed.
    """

    tool_name: str = Field(..., description="Name of the tool being used (e.g., 'Bash', 'Edit', 'Write')")
    tool_input: dict[str, Any] = Field(..., description="Input parameters passed to the tool")


class PostToolUsePayload(PreToolUsePayload):
    """Payload for PostToolUse events.

    Captured after Claude has used a tool and received the response.
    Inherits all fields from PreToolUsePayload and adds the response.
    """

    tool_response: dict[str, Any] = Field(..., description="Response received from the tool execution")


class NotificationPayload(BaseEventPayload):
    """Payload for Notification events.

    Captured when Claude displays notifications to the user.
    """

    message: str = Field(..., description="The notification message text")
    title: str = Field(default="Claude Code", description="The notification title")


class SessionStartPayload(BaseEventPayload):
    """Payload for SessionStart events.

    Captured when a new Claude session begins.
    """

    source: Literal["startup", "resume", "clear"] = Field(..., description="How the session was started")


# Union type for all payload types
EventPayload = PreToolUsePayload | PostToolUsePayload | NotificationPayload | SessionStartPayload | BaseEventPayload


class ClaudeEvent(BaseModel):
    """Wrapper for Claude events with metadata.

    This is the main event model that gets stored in the database.
    It contains the parsed payload, metadata, and the original raw data.

    Example:
        ```python
        from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload

        payload = PreToolUsePayload(
            session_id="sess_123",
            transcript_path="/tmp/claude.jsonl",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"}
        )

        event = ClaudeEvent(
            event_type="PreToolUse",
            payload=payload,
            raw_payload={"session_id": "sess_123", "tool_name": "Bash"}
        )

        assert event.event_id.startswith("evt_")
        assert isinstance(event.timestamp, float)
        ```
    """

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="forbid",
    )

    event_id: str = Field(
        default_factory=lambda: f"evt_{uuid4().hex[:12]}", description="Unique identifier for this event"
    )
    timestamp: float = Field(default_factory=time.time, description="Unix timestamp when the event occurred")
    event_type: str = Field(..., description="Type of event (e.g., 'PreToolUse', 'PostToolUse')")
    payload: EventPayload = Field(..., description="Parsed event payload with type-specific fields")
    raw_payload: dict[str, Any] = Field(..., description="Original raw JSON data from Claude hook")
