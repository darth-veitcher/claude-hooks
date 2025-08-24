"""Tests for async storage manager."""

import pytest
from sqlalchemy import select

from claude_hooks.core.events import ClaudeEvent, NotificationPayload, PreToolUsePayload
from claude_hooks.core.models import ClaudeEventModel, SessionModel
from claude_hooks.core.storage import AsyncStorageManager


@pytest.mark.asyncio
class TestAsyncStorageManager:
    """Tests for AsyncStorageManager."""

    async def test_initialization(self):
        """Test storage manager initialization."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        assert storage.database_url == "sqlite+aiosqlite:///:memory:"
        assert storage.engine is None
        assert storage.async_session is None

        # Initialize
        await storage.initialize()

        assert storage.engine is not None
        assert storage.async_session is not None

        await storage.close()

    async def test_initialization_with_default_url(self):
        """Test storage manager initialization with default URL."""
        storage = AsyncStorageManager()
        assert storage.database_url == "sqlite+aiosqlite:///claude_events.db"

        await storage.initialize()
        await storage.close()

    async def test_store_event(self):
        """Test storing a single event."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test event
        payload = PreToolUsePayload(
            session_id="test_session_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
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

        # Store event
        await storage.store_event(event)

        # Verify event was stored
        async with storage.get_session() as session:
            stmt = select(ClaudeEventModel).where(ClaudeEventModel.event_id == "evt_test123456")
            result = await session.execute(stmt)
            stored_event = result.scalar_one()

            assert stored_event.event_id == "evt_test123456"
            assert stored_event.event_type == "PreToolUse"
            assert stored_event.session_id == "test_session_123"
            assert stored_event.tool_name == "Bash"
            assert stored_event.tool_input == {"command": "ls -la"}

        await storage.close()

    async def test_store_event_creates_session(self):
        """Test that storing an event creates/updates session tracking."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test event
        payload = NotificationPayload(
            session_id="new_session_456",
            transcript_path="/tmp/new.jsonl",
            cwd="/new_project",
            hook_event_name="Notification",
            message="Test message",
        )

        event = ClaudeEvent(event_type="Notification", payload=payload, raw_payload={"message": "Test message"})

        # Store event
        await storage.store_event(event)

        # Verify session was created
        async with storage.get_session() as session:
            stmt = select(SessionModel).where(SessionModel.session_id == "new_session_456")
            result = await session.execute(stmt)
            session_model = result.scalar_one()

            assert session_model.session_id == "new_session_456"
            assert session_model.first_event_time == event.timestamp
            assert session_model.last_event_time == event.timestamp
            assert session_model.event_count == 1
            assert session_model.project_path == "/new_project"

        await storage.close()

    async def test_store_event_updates_existing_session(self):
        """Test that storing an event updates existing session tracking."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        session_id = "existing_session_789"

        # Store first event
        payload1 = PreToolUsePayload(
            session_id=session_id,
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PreToolUse",
            tool_name="Read",
            tool_input={"file_path": "test.py"},
        )

        event1 = ClaudeEvent(
            timestamp=1692800000.0, event_type="PreToolUse", payload=payload1, raw_payload={"first": "event"}
        )

        await storage.store_event(event1)

        # Store second event
        payload2 = PreToolUsePayload(
            session_id=session_id,
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PreToolUse",
            tool_name="Write",
            tool_input={"file_path": "output.py", "content": "code"},
        )

        event2 = ClaudeEvent(
            timestamp=1692800300.0,  # 5 minutes later
            event_type="PreToolUse",
            payload=payload2,
            raw_payload={"second": "event"},
        )

        await storage.store_event(event2)

        # Verify session was updated
        async with storage.get_session() as session:
            stmt = select(SessionModel).where(SessionModel.session_id == session_id)
            result = await session.execute(stmt)
            session_model = result.scalar_one()

            assert session_model.session_id == session_id
            assert session_model.first_event_time == 1692800000.0  # First event time
            assert session_model.last_event_time == 1692800300.0  # Second event time
            assert session_model.event_count == 2

        await storage.close()

    async def test_get_events_no_filters(self):
        """Test getting events without filters."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Store multiple events
        events_data = [
            ("evt_1", "PreToolUse", "Bash", "session1"),
            ("evt_2", "PostToolUse", "Edit", "session1"),
            ("evt_3", "Notification", None, "session2"),
        ]

        for event_id, event_type, tool_name, session_id in events_data:
            if event_type == "Notification":
                payload = NotificationPayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name="Notification",
                    message="Test message",
                )
            else:
                payload = PreToolUsePayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name=event_type,
                    tool_name=tool_name or "Unknown",
                    tool_input={"test": "data"},
                )

            event = ClaudeEvent(event_id=event_id, event_type=event_type, payload=payload, raw_payload={"test": "data"})
            await storage.store_event(event)

        # Get all events
        events = await storage.get_events()

        assert len(events) == 3
        # Events should be ordered by timestamp descending (most recent first)
        event_ids = [e.event_id for e in events]
        assert "evt_3" in event_ids
        assert "evt_2" in event_ids
        assert "evt_1" in event_ids

        await storage.close()

    async def test_get_events_with_filters(self):
        """Test getting events with various filters."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Store test events (same as above)
        events_data = [
            ("evt_1", "PreToolUse", "Bash", "session1"),
            ("evt_2", "PostToolUse", "Edit", "session1"),
            ("evt_3", "Notification", None, "session2"),
        ]

        for event_id, event_type, tool_name, session_id in events_data:
            if event_type == "Notification":
                payload = NotificationPayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name="Notification",
                    message="Test message",
                )
            else:
                payload = PreToolUsePayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name=event_type,
                    tool_name=tool_name or "Unknown",
                    tool_input={"test": "data"},
                )

            event = ClaudeEvent(event_id=event_id, event_type=event_type, payload=payload, raw_payload={"test": "data"})
            await storage.store_event(event)

        # Filter by event type
        pre_tool_events = await storage.get_events(event_type="PreToolUse")
        assert len(pre_tool_events) == 1
        assert pre_tool_events[0].event_id == "evt_1"

        # Filter by session
        session1_events = await storage.get_events(session_id="session1")
        assert len(session1_events) == 2
        session1_ids = [e.event_id for e in session1_events]
        assert "evt_1" in session1_ids
        assert "evt_2" in session1_ids

        # Filter by tool name
        bash_events = await storage.get_events(tool_name="Bash")
        assert len(bash_events) == 1
        assert bash_events[0].event_id == "evt_1"

        # Test limit and offset
        limited_events = await storage.get_events(limit=2, offset=0)
        assert len(limited_events) == 2

        offset_events = await storage.get_events(limit=2, offset=1)
        assert len(offset_events) == 2

        await storage.close()

    async def test_get_overall_stats(self):
        """Test getting overall statistics."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Initially should have no stats
        stats = await storage.get_overall_stats()
        assert stats["total_events"] == 0
        assert stats["total_sessions"] == 0
        assert stats["pre_tool_use_count"] == 0
        assert stats["top_tools"] == []

        # Store some events
        events_data = [
            ("PreToolUse", "Bash", "session1"),
            ("PreToolUse", "Bash", "session1"),
            ("PreToolUse", "Edit", "session1"),
            ("PostToolUse", "Write", "session2"),
            ("Notification", None, "session2"),
        ]

        for event_type, tool_name, session_id in events_data:
            if event_type == "Notification":
                payload = NotificationPayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name="Notification",
                    message="Test message",
                )
            else:
                payload = PreToolUsePayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name=event_type,
                    tool_name=tool_name or "Unknown",
                    tool_input={"test": "data"},
                )

            event = ClaudeEvent(event_type=event_type, payload=payload, raw_payload={"test": "data"})
            await storage.store_event(event)

        # Get updated stats
        stats = await storage.get_overall_stats()

        assert stats["total_events"] == 5
        assert stats["total_sessions"] == 2
        assert stats["pre_tool_use_count"] == 3

        # Top tools should be ordered by usage
        top_tools = stats["top_tools"]
        assert len(top_tools) >= 1
        # Bash should be the top tool (used 2 times)
        assert top_tools[0][0] == "Bash"
        assert top_tools[0][1] == 2

        await storage.close()

    async def test_get_session_context_manager(self):
        """Test the session context manager."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Test normal usage
        async with storage.get_session() as session:
            assert session is not None
            # Session should automatically commit on successful exit

        # Test that exception triggers rollback
        with pytest.raises(Exception, match="Test exception"):
            async with storage.get_session() as session:
                # Do something that would be rolled back
                event = ClaudeEventModel(
                    event_id="evt_test", timestamp=1692800000.0, event_type="Test", session_id="test", raw_payload={}
                )
                session.add(event)
                # Force an exception
                raise Exception("Test exception")

        await storage.close()

    async def test_get_session_without_initialization(self):
        """Test that get_session raises error if not initialized."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")

        with pytest.raises(RuntimeError, match="Storage not initialized"):
            async with storage.get_session() as _:
                pass

    async def test_close(self):
        """Test closing the storage manager."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        assert storage.engine is not None

        await storage.close()
        # After closing, engine should be disposed
        # We can't easily test this without accessing private attributes

    async def test_store_event_with_complex_data(self):
        """Test storing events with complex JSON data."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create event with complex nested data
        complex_input = {
            "files": ["file1.py", "file2.py"],
            "options": {"recursive": True, "verbose": False},
            "nested": {"deep": {"data": [1, 2, 3], "metadata": {"key": "value"}}},
        }

        payload = PreToolUsePayload(
            session_id="complex_session",
            transcript_path="/tmp/complex.jsonl",
            cwd="/complex/project",
            hook_event_name="PreToolUse",
            tool_name="ComplexTool",
            tool_input=complex_input,
        )

        event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload={"original": complex_input})

        # Store and retrieve
        await storage.store_event(event)

        events = await storage.get_events(session_id="complex_session")
        assert len(events) == 1

        stored_event = events[0]
        assert stored_event.tool_input == complex_input
        assert stored_event.raw_payload == {"original": complex_input}

        await storage.close()

    async def test_get_session_events(self):
        """Test getting events for a specific session."""
        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test events
        session_id = "test_session_456"
        events_data = [
            ("evt_1", "PreToolUse", "Bash", 1692800000.0),
            ("evt_2", "PostToolUse", "Edit", 1692800100.0),
            ("evt_3", "Notification", None, 1692800200.0),
        ]

        for event_id, event_type, tool_name, timestamp in events_data:
            if event_type == "Notification":
                payload = NotificationPayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name="Notification",
                    message="Test message",
                )
            else:
                payload = PreToolUsePayload(
                    session_id=session_id,
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name=event_type,
                    tool_name=tool_name or "Unknown",
                    tool_input={"test": "data"},
                )

            event = ClaudeEvent(
                event_id=event_id,
                timestamp=timestamp,
                event_type=event_type,
                payload=payload,
                raw_payload={"test": "data"},
            )
            await storage.store_event(event)

        # Get session events
        session_events = await storage.get_session_events(session_id, limit=10)

        assert len(session_events) == 3
        # Should be ordered chronologically (oldest first)
        assert session_events[0].event_id == "evt_1"
        assert session_events[1].event_id == "evt_2"
        assert session_events[2].event_id == "evt_3"

        await storage.close()

    async def test_get_events_by_timerange(self):
        """Test getting events by time range."""
        from datetime import datetime, timedelta

        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test events with different timestamps
        base_time = datetime.now()
        events_data = [
            ("evt_1", base_time - timedelta(hours=2)),
            ("evt_2", base_time - timedelta(hours=1)),
            ("evt_3", base_time - timedelta(minutes=30)),
        ]

        for event_id, event_time in events_data:
            payload = PreToolUsePayload(
                session_id="test_session",
                transcript_path="/tmp/test.jsonl",
                hook_event_name="PreToolUse",
                tool_name="Bash",
                tool_input={"test": "data"},
            )

            event = ClaudeEvent(
                event_id=event_id,
                timestamp=event_time.timestamp(),
                event_type="PreToolUse",
                payload=payload,
                raw_payload={"test": "data"},
            )
            await storage.store_event(event)

        # Query last hour
        start_time = base_time - timedelta(hours=1, minutes=30)
        events = await storage.get_events_by_timerange(start_time)

        assert len(events) == 2  # evt_2 and evt_3
        # Should be ordered by timestamp desc (newest first)
        assert events[0].event_id == "evt_3"
        assert events[1].event_id == "evt_2"

        await storage.close()

    async def test_get_tool_usage_stats(self):
        """Test getting tool usage statistics."""
        from datetime import datetime, timedelta

        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test events with different tools
        base_time = datetime.now()
        events_data = [
            ("Bash", 3),  # Bash used 3 times
            ("Edit", 2),  # Edit used 2 times
            ("Write", 1),  # Write used 1 time
        ]

        for tool_name, count in events_data:
            for i in range(count):
                payload = PreToolUsePayload(
                    session_id=f"session_{i}",
                    transcript_path="/tmp/test.jsonl",
                    hook_event_name="PreToolUse",
                    tool_name=tool_name,
                    tool_input={"test": "data"},
                )

                event = ClaudeEvent(
                    timestamp=(base_time - timedelta(minutes=i)).timestamp(),
                    event_type="PreToolUse",
                    payload=payload,
                    raw_payload={"test": "data"},
                )
                await storage.store_event(event)

        # Get tool usage stats
        stats = await storage.get_tool_usage_stats(hours=24)

        assert len(stats) == 3
        # Should be ordered by count desc
        assert stats[0]["tool_name"] == "Bash"
        assert stats[0]["count"] == 3
        assert stats[1]["tool_name"] == "Edit"
        assert stats[1]["count"] == 2
        assert stats[2]["tool_name"] == "Write"
        assert stats[2]["count"] == 1

        await storage.close()

    async def test_get_active_sessions(self):
        """Test getting active sessions."""
        from datetime import datetime, timedelta

        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        # Create test events for different sessions
        base_time = datetime.now()
        sessions_data = [
            ("session_1", base_time - timedelta(minutes=10)),
            ("session_2", base_time - timedelta(minutes=30)),
            ("session_3", base_time - timedelta(hours=2)),  # Outside 1 hour window
        ]

        for session_id, event_time in sessions_data:
            payload = PreToolUsePayload(
                session_id=session_id,
                transcript_path="/tmp/test.jsonl",
                hook_event_name="PreToolUse",
                tool_name="Bash",
                tool_input={"test": "data"},
            )

            event = ClaudeEvent(
                timestamp=event_time.timestamp(), event_type="PreToolUse", payload=payload, raw_payload={"test": "data"}
            )
            await storage.store_event(event)

        # Get active sessions in last hour
        active_sessions = await storage.get_active_sessions(hours=1)

        assert len(active_sessions) == 2  # session_1 and session_2
        # Should be ordered by last_activity desc
        assert active_sessions[0]["session_id"] == "session_1"
        assert active_sessions[1]["session_id"] == "session_2"

        await storage.close()
