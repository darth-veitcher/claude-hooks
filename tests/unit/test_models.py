"""Tests for SQLAlchemy models."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from claude_hooks.core.models import Base, ClaudeEventModel, SessionModel


class TestClaudeEventModel:
    """Tests for ClaudeEventModel."""

    def test_claude_event_model_creation(self):
        """Test creating ClaudeEventModel instance."""
        event = ClaudeEventModel(
            event_id="evt_test123456",
            timestamp=1692800000.0,
            event_type="PreToolUse",
            session_id="test_session_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PreToolUse",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
            raw_payload={"raw": "data"},
        )

        assert event.event_id == "evt_test123456"
        assert event.timestamp == 1692800000.0
        assert event.event_type == "PreToolUse"
        assert event.session_id == "test_session_123"
        assert event.tool_name == "Bash"
        assert event.tool_input == {"command": "ls -la"}
        assert event.raw_payload == {"raw": "data"}

    def test_claude_event_model_nullable_fields(self):
        """Test ClaudeEventModel with nullable fields."""
        event = ClaudeEventModel(
            event_id="evt_minimal123",
            timestamp=1692800000.0,
            event_type="Notification",
            session_id="test_session_123",
            notification_message="Test message",
            raw_payload={"message": "Test message"},
        )

        assert event.event_id == "evt_minimal123"
        assert event.tool_name is None
        assert event.tool_input is None
        assert event.tool_response is None
        assert event.notification_message == "Test message"
        assert event.notification_title is None

    def test_claude_event_model_all_fields(self):
        """Test ClaudeEventModel with all fields populated."""
        event = ClaudeEventModel(
            event_id="evt_full123456",
            timestamp=1692800000.0,
            event_type="PostToolUse",
            session_id="test_session_123",
            transcript_path="/tmp/test.jsonl",
            cwd="/project",
            hook_event_name="PostToolUse",
            tool_name="Edit",
            tool_input={"file_path": "test.py", "content": "print('hello')"},
            tool_response={"success": True, "changes": ["line 1 added"]},
            raw_payload={"complete": "data"},
        )

        assert event.tool_name == "Edit"
        assert event.tool_input == {"file_path": "test.py", "content": "print('hello')"}
        assert event.tool_response == {"success": True, "changes": ["line 1 added"]}


class TestSessionModel:
    """Tests for SessionModel."""

    def test_session_model_creation(self):
        """Test creating SessionModel instance."""
        session = SessionModel(
            session_id="test_session_123",
            first_event_time=1692800000.0,
            last_event_time=1692800300.0,
            event_count=5,
            project_path="/project",
        )

        assert session.session_id == "test_session_123"
        assert session.first_event_time == 1692800000.0
        assert session.last_event_time == 1692800300.0
        assert session.event_count == 5
        assert session.project_path == "/project"

    def test_session_model_defaults(self):
        """Test SessionModel with default values."""
        session = SessionModel(session_id="test_session_456")

        assert session.session_id == "test_session_456"
        assert session.first_event_time is None
        assert session.last_event_time is None
        assert session.event_count == 0
        assert session.project_path is None
        # created_at will be None for in-memory objects without database interaction
        # The server_default only applies when actually inserting into database

    def test_session_model_nullable_fields(self):
        """Test SessionModel nullable fields."""
        session = SessionModel(session_id="test_session_789", event_count=10)

        assert session.session_id == "test_session_789"
        assert session.event_count == 10
        assert session.first_event_time is None
        assert session.last_event_time is None


@pytest.mark.asyncio
class TestDatabaseIntegration:
    """Integration tests for models with database."""

    async def test_create_tables_sqlite(self):
        """Test creating tables in SQLite database."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Verify tables were created by checking metadata
        assert "claude_events" in Base.metadata.tables
        assert "sessions" in Base.metadata.tables

        await engine.dispose()

    async def test_insert_and_query_event(self):
        """Test inserting and querying events."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = async_sessionmaker(engine, class_=AsyncSession)

        # Insert event
        async with async_session() as session:
            event = ClaudeEventModel(
                event_id="evt_test123456",
                timestamp=1692800000.0,
                event_type="PreToolUse",
                session_id="test_session_123",
                tool_name="Bash",
                tool_input={"command": "ls -la"},
                raw_payload={"raw": "data"},
            )
            session.add(event)
            await session.commit()

        # Query event
        async with async_session() as session:
            from sqlalchemy import select

            stmt = select(ClaudeEventModel).where(ClaudeEventModel.event_id == "evt_test123456")
            result = await session.execute(stmt)
            retrieved_event = result.scalar_one()

            assert retrieved_event.event_id == "evt_test123456"
            assert retrieved_event.tool_name == "Bash"
            assert retrieved_event.tool_input == {"command": "ls -la"}

        await engine.dispose()

    async def test_insert_and_query_session(self):
        """Test inserting and querying sessions."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = async_sessionmaker(engine, class_=AsyncSession)

        # Insert session
        async with async_session() as session:
            session_model = SessionModel(
                session_id="test_session_123", first_event_time=1692800000.0, event_count=1, project_path="/project"
            )
            session.add(session_model)
            await session.commit()

        # Query session
        async with async_session() as session:
            from sqlalchemy import select

            stmt = select(SessionModel).where(SessionModel.session_id == "test_session_123")
            result = await session.execute(stmt)
            retrieved_session = result.scalar_one()

            assert retrieved_session.session_id == "test_session_123"
            assert retrieved_session.first_event_time == 1692800000.0
            assert retrieved_session.event_count == 1
            assert retrieved_session.project_path == "/project"

        await engine.dispose()

    async def test_indexes_created(self):
        """Test that database indexes are created correctly."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

            # Check that indexes exist in metadata
            table = Base.metadata.tables["claude_events"]
            index_names = [idx.name for idx in table.indexes]

            # Should have our custom indexes
            assert any(
                "timestamp" in idx_name.lower() or "session" in idx_name.lower() for idx_name in index_names if idx_name
            )

        await engine.dispose()

    async def test_json_field_serialization(self):
        """Test JSON field serialization and deserialization."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = async_sessionmaker(engine, class_=AsyncSession)

        complex_input = {
            "command": "python -c 'print(\"hello world\")'",
            "options": ["--verbose", "--debug"],
            "nested": {"key": "value", "number": 42},
        }

        # Insert event with complex JSON
        async with async_session() as session:
            event = ClaudeEventModel(
                event_id="evt_json_test",
                timestamp=1692800000.0,
                event_type="PreToolUse",
                session_id="test_session_json",
                tool_name="Python",
                tool_input=complex_input,
                raw_payload={"original": complex_input},
            )
            session.add(event)
            await session.commit()

        # Query and verify JSON deserialization
        async with async_session() as session:
            from sqlalchemy import select

            stmt = select(ClaudeEventModel).where(ClaudeEventModel.event_id == "evt_json_test")
            result = await session.execute(stmt)
            retrieved_event = result.scalar_one()

            assert retrieved_event.tool_input == complex_input
            assert retrieved_event.raw_payload == {"original": complex_input}

        await engine.dispose()
