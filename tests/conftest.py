"""Test configuration and fixtures for claude-hooks."""

import asyncio
import json
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import pytest

from claude_hooks.core.storage import AsyncStorageManager


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_events() -> dict[str, Any]:
    """Load sample event data from fixtures."""
    fixtures_path = Path(__file__).parent / "fixtures" / "sample_events.json"
    with open(fixtures_path) as f:
        return json.load(f)


@pytest.fixture
def mock_database_url() -> str:
    """Mock database URL for testing."""
    return "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def storage() -> AsyncGenerator[AsyncStorageManager, None]:
    """Create in-memory SQLite storage for testing."""
    storage_manager = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
    await storage_manager.initialize()
    yield storage_manager
    await storage_manager.close()


@pytest.fixture
async def populated_storage(storage: AsyncStorageManager, sample_events: dict[str, Any]) -> AsyncStorageManager:
    """Create storage with sample data."""
    from claude_hooks.core.events import ClaudeEvent
    from claude_hooks.utils.json_utils import parse_event_payload

    # Create sample events
    test_events = [
        ClaudeEvent(
            event_type="PreToolUse",
            payload=parse_event_payload("PreToolUse", sample_events["pre_tool_use_event"]),
            raw_payload=sample_events["pre_tool_use_event"],
        ),
        ClaudeEvent(
            event_type="PostToolUse",
            payload=parse_event_payload("PostToolUse", sample_events["post_tool_use_event"]),
            raw_payload=sample_events["post_tool_use_event"],
        ),
        ClaudeEvent(
            event_type="Notification",
            payload=parse_event_payload("Notification", sample_events["notification_event"]),
            raw_payload=sample_events["notification_event"],
        ),
        ClaudeEvent(
            event_type="SessionStart",
            payload=parse_event_payload("SessionStart", sample_events["session_start_event"]),
            raw_payload=sample_events["session_start_event"],
        ),
    ]

    # Store sample events
    for event in test_events:
        await storage.store_event(event)

    return storage
