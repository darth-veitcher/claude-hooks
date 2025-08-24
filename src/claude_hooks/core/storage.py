"""Async storage manager for Claude Hooks Framework."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from claude_hooks.core.events import ClaudeEvent
from claude_hooks.core.models import Base, ClaudeEventModel, SessionModel

logger = structlog.get_logger()


class AsyncStorageManager:
    """Async storage manager for Claude events with optimized performance.

    This class handles all database operations for Claude events including
    event storage, querying, and statistics collection. It uses async
    SQLAlchemy for high-performance database operations.

    Example:
        ```python
        from claude_hooks.core.storage import AsyncStorageManager
        from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload

        # Initialize storage
        storage = AsyncStorageManager("sqlite+aiosqlite:///events.db")
        await storage.initialize()

        # Store an event
        payload = PreToolUsePayload(...)
        event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload={})
        await storage.store_event(event)

        # Query events
        events = await storage.get_events(event_type="PreToolUse", limit=10)

        # Clean up
        await storage.close()
        ```
    """

    def __init__(self, database_url: str | None = None):
        """Initialize storage manager.

        Args:
            database_url: Database URL (SQLite or PostgreSQL).
                         Defaults to "sqlite+aiosqlite:///claude_events.db"
        """
        self.database_url = database_url or "sqlite+aiosqlite:///claude_events.db"
        self.engine: AsyncEngine | None = None
        self.async_session: async_sessionmaker[AsyncSession] | None = None

    async def initialize(self) -> None:
        """Initialize database connection and create tables.

        Sets up the async database engine with optimized connection pooling
        and creates all required tables.

        Raises:
            Exception: If database initialization fails

        Example:
            ```python
            storage = AsyncStorageManager()
            await storage.initialize()
            ```
        """
        # Create async engine with optimized settings
        if "sqlite" in self.database_url.lower():
            # SQLite doesn't support connection pooling parameters
            self.engine = create_async_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
            )
        else:
            # PostgreSQL and other databases support connection pooling
            self.engine = create_async_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,  # Verify connections before use
                pool_timeout=30,
            )

        # Create session factory
        self.async_session = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

        # Create tables if they don't exist
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database initialized", url=self.database_url)

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session context manager with automatic transaction handling.

        This context manager provides automatic commit/rollback behavior:
        - Commits on successful completion
        - Rolls back on any exception

        Yields:
            AsyncSession: Database session for operations

        Raises:
            RuntimeError: If storage is not initialized

        Example:
            ```python
            async with storage.get_session() as session:
                # Database operations here
                event = ClaudeEventModel(...)
                session.add(event)
                # Automatic commit on exit
            ```
        """
        if not self.async_session:
            raise RuntimeError("Storage not initialized. Call initialize() first.")

        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def store_event(self, event: ClaudeEvent) -> None:
        """Store a Claude event in the database with session tracking.

        This method stores the event and automatically creates or updates
        the session tracking information for analytics.

        Args:
            event: ClaudeEvent instance to store

        Raises:
            Exception: If storage fails

        Example:
            ```python
            payload = PreToolUsePayload(...)
            event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload={})
            await storage.store_event(event)
            ```
        """
        async with self.get_session() as session:
            # Extract payload data
            payload_dict = event.payload.model_dump()

            # Create event model
            event_model = ClaudeEventModel(
                event_id=event.event_id,
                timestamp=event.timestamp,
                event_type=event.event_type,
                session_id=payload_dict["session_id"],
                transcript_path=payload_dict.get("transcript_path"),
                cwd=payload_dict.get("cwd"),
                hook_event_name=payload_dict.get("hook_event_name"),
                tool_name=payload_dict.get("tool_name"),
                tool_input=payload_dict.get("tool_input"),
                tool_response=payload_dict.get("tool_response"),
                notification_message=payload_dict.get("message"),
                notification_title=payload_dict.get("title"),
                raw_payload=event.raw_payload,
            )

            session.add(event_model)

            # Update session tracking
            session_id = payload_dict["session_id"]
            stmt = select(SessionModel).where(SessionModel.session_id == session_id)
            result = await session.execute(stmt)
            session_model = result.scalar_one_or_none()

            if session_model:
                # Update existing session
                session_model.last_event_time = event.timestamp
                session_model.event_count += 1
            else:
                # Create new session
                session_model = SessionModel(
                    session_id=session_id,
                    first_event_time=event.timestamp,
                    last_event_time=event.timestamp,
                    event_count=1,
                    project_path=payload_dict.get("cwd"),
                )
                session.add(session_model)

            await session.commit()

            logger.debug(
                "Event stored successfully", event_id=event.event_id, event_type=event.event_type, session_id=session_id
            )

    async def get_events(
        self,
        event_type: str | None = None,
        session_id: str | None = None,
        tool_name: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ClaudeEventModel]:
        """Query events from the database with flexible filtering.

        Args:
            event_type: Filter by event type (e.g., "PreToolUse", "PostToolUse")
            session_id: Filter by Claude session ID
            tool_name: Filter by tool name (e.g., "Bash", "Edit")
            limit: Maximum number of events to return (default: 100)
            offset: Number of events to skip (default: 0)

        Returns:
            List of ClaudeEventModel instances ordered by timestamp (newest first)

        Example:
            ```python
            # Get recent PreToolUse events
            events = await storage.get_events(event_type="PreToolUse", limit=10)

            # Get all events for a session
            session_events = await storage.get_events(session_id="sess_123")

            # Get events with pagination
            page1 = await storage.get_events(limit=50, offset=0)
            page2 = await storage.get_events(limit=50, offset=50)
            ```
        """
        async with self.get_session() as session:
            stmt = select(ClaudeEventModel)

            # Apply filters
            conditions = []
            if event_type:
                conditions.append(ClaudeEventModel.event_type == event_type)
            if session_id:
                conditions.append(ClaudeEventModel.session_id == session_id)
            if tool_name:
                conditions.append(ClaudeEventModel.tool_name == tool_name)

            if conditions:
                stmt = stmt.where(and_(*conditions))

            # Order by timestamp descending (newest first) and apply pagination
            stmt = stmt.order_by(ClaudeEventModel.timestamp.desc())
            stmt = stmt.limit(limit).offset(offset)

            result = await session.execute(stmt)
            events = list(result.scalars().all())

            logger.debug(
                "Events queried successfully",
                count=len(events),
                event_type=event_type,
                session_id=session_id,
                tool_name=tool_name,
            )

            return events

    async def get_overall_stats(self) -> dict[str, Any]:
        """Get overall database statistics for analytics and monitoring.

        Calculates comprehensive statistics including event counts,
        session information, and tool usage patterns.

        Returns:
            Dictionary containing:
            - total_events: Total number of events stored
            - total_sessions: Total number of unique sessions
            - pre_tool_use_count: Number of PreToolUse events
            - top_tools: List of (tool_name, count) tuples ordered by usage

        Example:
            ```python
            stats = await storage.get_overall_stats()
            # Total events: stats['total_events']
            # Most used tool: stats['top_tools'][0][0]
            ```
        """
        async with self.get_session() as session:
            # Count total events
            total_events_result = await session.execute(select(func.count()).select_from(ClaudeEventModel))
            total_events = total_events_result.scalar() or 0

            # Count total sessions
            total_sessions_result = await session.execute(select(func.count()).select_from(SessionModel))
            total_sessions = total_sessions_result.scalar() or 0

            # Count PreToolUse events
            pre_tool_use_result = await session.execute(
                select(func.count()).select_from(ClaudeEventModel).where(ClaudeEventModel.event_type == "PreToolUse")
            )
            pre_tool_use_count = pre_tool_use_result.scalar() or 0

            # Get top tools by usage count
            top_tools_stmt = (
                select(ClaudeEventModel.tool_name, func.count().label("count"))
                .where(ClaudeEventModel.tool_name.isnot(None))
                .group_by(ClaudeEventModel.tool_name)
                .order_by(func.count().desc())
                .limit(5)
            )

            top_tools_result = await session.execute(top_tools_stmt)
            top_tools = [(row.tool_name, row.count) for row in top_tools_result]

            stats = {
                "total_events": total_events,
                "total_sessions": total_sessions,
                "pre_tool_use_count": pre_tool_use_count,
                "top_tools": top_tools,
            }

            logger.debug("Statistics calculated", **stats)

            return stats

    async def close(self) -> None:
        """Close database connections and clean up resources.

        Should be called when shutting down the application to
        properly dispose of database connections.

        Example:
            ```python
            # At application shutdown
            await storage.close()
            ```
        """
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connections closed")
