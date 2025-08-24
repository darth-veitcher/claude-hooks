"""SQLAlchemy models for Claude Hooks Framework using SQLAlchemy v2."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """SQLAlchemy declarative base with modern SQLAlchemy v2 syntax."""

    pass


class ClaudeEventModel(Base):
    """SQLAlchemy model for Claude events with optimized indexing.

    This model stores all Claude Code lifecycle events with efficient
    querying support through strategic indexing.

    Example:
        ```python
        from claude_hooks.core.models import ClaudeEventModel

        event = ClaudeEventModel(
            event_id="evt_abc123456789",
            timestamp=time.time(),
            event_type="PreToolUse",
            session_id="sess_123",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
            raw_payload={"original": "data"}
        )
        ```
    """

    __tablename__ = "claude_events"

    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, doc="Auto-incrementing primary key")

    event_id: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, doc="Unique event identifier from Claude"
    )

    # Core event fields with indexes for performance
    timestamp: Mapped[float] = mapped_column(
        Float, nullable=False, index=True, doc="Unix timestamp when event occurred"
    )

    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True, doc="Type of event (PreToolUse, PostToolUse, etc.)"
    )

    session_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Claude session identifier")

    # Common fields from BaseEventPayload
    transcript_path: Mapped[str | None] = mapped_column(String(500), doc="Path to the Claude transcript file")

    cwd: Mapped[str | None] = mapped_column(String(500), doc="Current working directory when event occurred")

    hook_event_name: Mapped[str | None] = mapped_column(String(50), doc="Name of the Claude hook that fired")

    # Tool-specific fields for PreToolUse and PostToolUse events
    tool_name: Mapped[str | None] = mapped_column(
        String(50), index=True, doc="Name of the tool being used (Bash, Edit, Write, etc.)"
    )

    tool_input: Mapped[dict | None] = mapped_column(JSON, doc="Input parameters passed to the tool")

    tool_response: Mapped[dict | None] = mapped_column(
        JSON, doc="Response received from tool execution (PostToolUse only)"
    )

    # Notification-specific fields
    notification_message: Mapped[str | None] = mapped_column(String(1000), doc="Notification message text")

    notification_title: Mapped[str | None] = mapped_column(String(100), doc="Notification title")

    # Raw payload and metadata
    raw_payload: Mapped[dict] = mapped_column(JSON, nullable=False, doc="Original raw JSON data from Claude hook")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), doc="When this record was created in the database"
    )

    # Composite indexes for common query patterns
    __table_args__ = (
        Index("idx_session_time", "session_id", "timestamp"),
        Index("idx_type_session", "event_type", "session_id"),
        Index("idx_tool_time", "tool_name", "timestamp"),
    )


class SessionModel(Base):
    """SQLAlchemy model for session tracking and statistics.

    Tracks Claude Code sessions with aggregated statistics
    for efficient querying and analytics.

    Example:
        ```python
        from claude_hooks.core.models import SessionModel

        session = SessionModel(
            session_id="sess_abc123",
            first_event_time=time.time(),
            event_count=1,
            project_path="/path/to/project"
        )
        ```
    """

    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String(100), primary_key=True, doc="Unique session identifier from Claude")

    first_event_time: Mapped[float | None] = mapped_column(Float, doc="Timestamp of first event in this session")

    last_event_time: Mapped[float | None] = mapped_column(Float, doc="Timestamp of most recent event in this session")

    event_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0", doc="Total number of events in this session"
    )

    project_path: Mapped[str | None] = mapped_column(String(500), doc="Project directory path for this session")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), doc="When this session record was created"
    )

    def __init__(self, session_id: str, event_count: int = 0, **kwargs):
        """Initialize SessionModel with defaults."""
        super().__init__(session_id=session_id, event_count=event_count, **kwargs)
