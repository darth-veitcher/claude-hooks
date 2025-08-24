"""Async storage manager for Claude Hooks Framework."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any

import structlog
from sqlalchemy import and_, func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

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
        and creates all required tables. Enhanced with PostgreSQL-specific
        optimizations and better error handling.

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
            # SQLite-specific optimizations
            self.engine = create_async_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
                poolclass=StaticPool,
                connect_args={
                    "check_same_thread": False,
                    "timeout": 30,
                },
            )
        elif "postgresql" in self.database_url.lower():
            # PostgreSQL-specific optimizations
            self.engine = create_async_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
                pool_size=15,  # Increased for PostgreSQL
                max_overflow=25,  # Higher overflow for burst capacity
                pool_pre_ping=True,  # Verify connections before use
                pool_timeout=30,
                pool_recycle=3600,  # Recycle connections every hour
                connect_args={
                    "command_timeout": 60,
                    "server_settings": {
                        "application_name": "claude-hooks",
                        "jit": "off",  # Disable JIT for better performance on small queries
                    },
                },
            )
        else:
            # Generic database with basic connection pooling
            self.engine = create_async_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,  # Verify connections before use
                pool_timeout=30,
            )

        # Create session factory with optimized settings
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,  # Manual control over flushing for performance
        )

        # Create tables if they don't exist
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # PostgreSQL-specific optimizations
        if "postgresql" in self.database_url.lower():
            await self._optimize_postgresql_indexes()

        logger.info("Database initialized", url=self.database_url)

    async def _optimize_postgresql_indexes(self) -> None:
        """Create PostgreSQL-specific indexes for optimal query performance."""
        indexes = [
            # Covering index for common event queries
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_events_covering "
            "ON claude_events (event_type, timestamp DESC, session_id) "
            "INCLUDE (tool_name, event_id)",
            # Partial indexes for tool-specific queries
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_events_tool_active "
            "ON claude_events (tool_name, timestamp DESC) "
            "WHERE tool_name IS NOT NULL",
            # Index for recent events queries
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_events_recent "
            "ON claude_events (timestamp DESC) "
            "WHERE timestamp > (EXTRACT(EPOCH FROM NOW()) - 86400)",  # Last 24 hours
            # Session analytics index
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_analytics "
            "ON sessions (last_event_time DESC, event_count DESC)",
        ]

        async with self.get_session() as session:
            for index_sql in indexes:
                try:
                    await session.execute(text(index_sql))
                    await session.commit()
                except Exception as e:
                    logger.warning("Failed to create index", index=index_sql[:50], error=str(e))
                    await session.rollback()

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

    async def get_session_events(self, session_id: str, limit: int = 100) -> list[ClaudeEventModel]:
        """Get all events for a specific session with detailed analysis.

        Args:
            session_id: Session ID to analyze
            limit: Maximum number of events to return

        Returns:
            List of events ordered chronologically (oldest first)

        Example:
            ```python
            events = await storage.get_session_events("sess_abc123", limit=50)
            ```
        """
        async with self.get_session() as session:
            stmt = (
                select(ClaudeEventModel)
                .where(ClaudeEventModel.session_id == session_id)
                .order_by(ClaudeEventModel.timestamp.asc())  # Chronological order
                .limit(limit)
            )

            result = await session.execute(stmt)
            events = list(result.scalars().all())

            logger.debug("Session events retrieved", session_id=session_id, count=len(events))
            return events

    async def get_events_by_timerange(
        self,
        start_time: datetime,
        end_time: datetime | None = None,
        event_type: str | None = None,
        limit: int = 1000,
    ) -> list[ClaudeEventModel]:
        """Get events within a specific time range.

        Args:
            start_time: Start of time range
            end_time: End of time range (None for now)
            event_type: Optional event type filter
            limit: Maximum number of events to return

        Returns:
            List of events in the time range

        Example:
            ```python
            from datetime import datetime, timedelta

            start = datetime.now() - timedelta(hours=1)
            events = await storage.get_events_by_timerange(start)
            ```
        """
        end_timestamp = end_time.timestamp() if end_time else datetime.now().timestamp()
        start_timestamp = start_time.timestamp()

        async with self.get_session() as session:
            conditions = [
                ClaudeEventModel.timestamp >= start_timestamp,
                ClaudeEventModel.timestamp <= end_timestamp,
            ]

            if event_type:
                conditions.append(ClaudeEventModel.event_type == event_type)

            stmt = (
                select(ClaudeEventModel)
                .where(and_(*conditions))
                .order_by(ClaudeEventModel.timestamp.desc())
                .limit(limit)
            )

            result = await session.execute(stmt)
            events = list(result.scalars().all())

            logger.debug(
                "Time range events retrieved",
                start_time=start_time,
                end_time=end_time,
                event_type=event_type,
                count=len(events),
            )

            return events

    async def get_tool_usage_stats(self, hours: int = 24) -> list[dict[str, Any]]:
        """Get tool usage statistics for the specified time period.

        Args:
            hours: Number of hours to look back (default: 24)

        Returns:
            List of tool usage statistics

        Example:
            ```python
            stats = await storage.get_tool_usage_stats(hours=12)
            # [{"tool_name": "Bash", "count": 45, "last_used": 1692800000.0}, ...]
            ```
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cutoff_timestamp = cutoff_time.timestamp()

        async with self.get_session() as session:
            stmt = (
                select(
                    ClaudeEventModel.tool_name,
                    func.count().label("count"),
                    func.max(ClaudeEventModel.timestamp).label("last_used"),
                )
                .where(
                    and_(
                        ClaudeEventModel.tool_name.isnot(None),
                        ClaudeEventModel.timestamp >= cutoff_timestamp,
                    )
                )
                .group_by(ClaudeEventModel.tool_name)
                .order_by(func.count().desc())
            )

            result = await session.execute(stmt)
            stats = [
                {
                    "tool_name": row.tool_name,
                    "count": row.count,
                    "last_used": row.last_used,
                }
                for row in result
            ]

            logger.debug("Tool usage stats calculated", hours=hours, tools_count=len(stats))
            return stats

    async def get_active_sessions(self, hours: int = 24) -> list[dict[str, Any]]:
        """Get active sessions within the specified time period.

        Args:
            hours: Number of hours to look back (default: 24)

        Returns:
            List of active session information

        Example:
            ```python
            sessions = await storage.get_active_sessions(hours=6)
            # [{"session_id": "sess_123", "event_count": 45, "last_activity": 1692800000.0}, ...]
            ```
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cutoff_timestamp = cutoff_time.timestamp()

        async with self.get_session() as session:
            stmt = (
                select(SessionModel)
                .where(SessionModel.last_event_time >= cutoff_timestamp)
                .order_by(SessionModel.last_event_time.desc())
            )

            result = await session.execute(stmt)
            sessions = [
                {
                    "session_id": row.session_id,
                    "event_count": row.event_count,
                    "first_activity": row.first_event_time,
                    "last_activity": row.last_event_time,
                    "project_path": row.project_path,
                }
                for row in result.scalars().all()
            ]

            logger.debug("Active sessions retrieved", hours=hours, sessions_count=len(sessions))
            return sessions

    async def cleanup_old_events(self, days: int = 30) -> int:
        """Clean up old events to manage database size.

        Args:
            days: Number of days to retain (default: 30)

        Returns:
            Number of events deleted

        Example:
            ```python
            deleted_count = await storage.cleanup_old_events(days=90)
            logger.info(f"Deleted {deleted_count} old events")
            ```
        """
        cutoff_time = datetime.now() - timedelta(days=days)
        cutoff_timestamp = cutoff_time.timestamp()

        async with self.get_session() as session:
            # First, delete old events
            delete_stmt = ClaudeEventModel.__table__.delete().where(ClaudeEventModel.timestamp < cutoff_timestamp)

            result = await session.execute(delete_stmt)
            deleted_count = result.rowcount

            # Then, clean up orphaned sessions
            orphaned_sessions_stmt = select(SessionModel.session_id).where(
                ~SessionModel.session_id.in_(select(ClaudeEventModel.session_id).distinct())
            )

            orphaned_result = await session.execute(orphaned_sessions_stmt)
            orphaned_session_ids = [row[0] for row in orphaned_result]

            if orphaned_session_ids:
                delete_sessions_stmt = SessionModel.__table__.delete().where(
                    SessionModel.session_id.in_(orphaned_session_ids)
                )
                await session.execute(delete_sessions_stmt)

            await session.commit()

            logger.info(
                "Old events cleaned up",
                days=days,
                deleted_events=deleted_count,
                deleted_sessions=len(orphaned_session_ids),
            )

            return deleted_count
