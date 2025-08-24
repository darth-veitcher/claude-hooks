"""Tests for monitor CLI commands."""

import time
from unittest.mock import AsyncMock, Mock, patch

import pytest
from typer.testing import CliRunner

from claude_hooks.cli.monitor import app as monitor_app
from claude_hooks.core.storage import AsyncStorageManager


@pytest.fixture
def cli_runner():
    """Create CLI test runner."""
    return CliRunner()


@pytest.fixture
def mock_storage():
    """Mock storage with sample events for testing."""
    from datetime import datetime

    mock_storage = AsyncMock(spec=AsyncStorageManager)

    # Sample events for monitoring
    sample_events = [
        Mock(
            event_id="evt_1",
            timestamp=time.time() - 10,  # 10 seconds ago
            event_type="PreToolUse",
            session_id="sess_1",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
            raw_payload={"test": "data"},
            notification_message=None,
            created_at=datetime.now(),
        ),
        Mock(
            event_id="evt_2",
            timestamp=time.time() - 5,  # 5 seconds ago
            event_type="PostToolUse",
            session_id="sess_1",
            tool_name="Edit",
            tool_input={"file_path": "test.py"},
            tool_response={"success": True},
            raw_payload={"test": "data"},
            notification_message=None,
            created_at=datetime.now(),
        ),
    ]

    # Add missing attributes to all mocks
    for event in sample_events:
        for attr in ["transcript_path", "cwd", "hook_event_name", "notification_title"]:
            if not hasattr(event, attr):
                setattr(event, attr, None)

    mock_storage.get_events.return_value = sample_events
    mock_storage.initialize.return_value = None
    mock_storage.close.return_value = None
    mock_storage.database_url = "sqlite+aiosqlite:///:memory:"

    # Sample stats
    mock_storage.get_overall_stats.return_value = {
        "total_events": 100,
        "total_sessions": 5,
        "pre_tool_use_count": 45,
        "top_tools": [("Bash", 20), ("Edit", 15), ("Write", 10)],
    }

    return mock_storage


class TestMonitorLiveCommand:
    """Tests for monitor live command."""

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    @patch("claude_hooks.cli.monitor.Live")
    @patch("time.sleep")
    def test_live_command_basic(self, mock_sleep, mock_live_class, mock_storage_class, cli_runner, mock_storage):
        """Test basic live monitor command."""
        mock_storage_class.return_value = mock_storage
        mock_live_instance = Mock()
        mock_live_class.return_value.__enter__.return_value = mock_live_instance

        # Mock sleep to stop after one iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        result = cli_runner.invoke(monitor_app, ["live"])

        # Should exit gracefully on KeyboardInterrupt
        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with(None)
        mock_storage.initialize.assert_called_once()

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    @patch("claude_hooks.cli.monitor.Live")
    @patch("time.sleep")
    def test_live_command_with_options(self, mock_sleep, mock_live_class, mock_storage_class, cli_runner, mock_storage):
        """Test live monitor with custom options."""
        mock_storage_class.return_value = mock_storage
        mock_live_instance = Mock()
        mock_live_class.return_value.__enter__.return_value = mock_live_instance

        # Mock sleep to stop after one iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        result = cli_runner.invoke(
            monitor_app, ["live", "--refresh", "2.0", "--db", "postgresql://test:test@localhost/test"]
        )

        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with("postgresql://test:test@localhost/test")

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    def test_live_command_connection_failure(self, mock_storage_class, cli_runner):
        """Test live monitor with connection failure."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Connection failed")
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(monitor_app, ["live"])

        assert result.exit_code == 1
        assert "❌ Failed to connect to database" in result.stdout


class TestMonitorStatsCommand:
    """Tests for monitor stats command."""

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    def test_stats_command(self, mock_storage_class, cli_runner, mock_storage):
        """Test stats monitoring command."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(monitor_app, ["stats"])

        assert result.exit_code == 0
        assert "📊 Claude Hooks Statistics" in result.stdout
        mock_storage.get_overall_stats.assert_called_once()

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    @patch("time.sleep")
    def test_stats_command_with_refresh(self, mock_sleep, mock_storage_class, cli_runner, mock_storage):
        """Test stats monitoring with refresh interval."""
        mock_storage_class.return_value = mock_storage

        # Mock sleep to stop after one iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        result = cli_runner.invoke(monitor_app, ["stats", "--refresh", "1.0"])

        assert result.exit_code == 0
        mock_storage.get_overall_stats.assert_called()

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    def test_stats_command_failure(self, mock_storage_class, cli_runner):
        """Test stats command with database failure."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Database error")
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(monitor_app, ["stats"])

        assert result.exit_code == 1
        assert "❌ Failed to get statistics" in result.stdout


class TestMonitorEventsCommand:
    """Tests for monitor events command."""

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    @patch("time.sleep")
    def test_events_command(self, mock_sleep, mock_storage_class, cli_runner, mock_storage):
        """Test events monitoring command."""
        mock_storage_class.return_value = mock_storage

        # Mock sleep to stop after one iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        result = cli_runner.invoke(monitor_app, ["events"])

        assert result.exit_code == 0
        mock_storage.get_events.assert_called()

    @patch("claude_hooks.cli.monitor.AsyncStorageManager")
    @patch("time.sleep")
    def test_events_command_with_filters(self, mock_sleep, mock_storage_class, cli_runner, mock_storage):
        """Test events monitoring with filters."""
        mock_storage_class.return_value = mock_storage

        # Mock sleep to stop after one iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        result = cli_runner.invoke(monitor_app, ["events", "--type", "PreToolUse", "--limit", "5", "--refresh", "0.5"])

        assert result.exit_code == 0
        mock_storage.get_events.assert_called()

        # Verify filter was applied
        call_args = mock_storage.get_events.call_args
        assert call_args[1]["event_type"] == "PreToolUse"
        assert call_args[1]["limit"] == 5
