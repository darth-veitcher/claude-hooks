"""Tests for query CLI commands."""

import json
from unittest.mock import AsyncMock, Mock, patch

import pytest
from typer.testing import CliRunner

from claude_hooks.cli.query import app as query_app
from claude_hooks.core.storage import AsyncStorageManager


@pytest.fixture
def cli_runner():
    """Create CLI test runner."""
    return CliRunner()


@pytest.fixture
def mock_storage_with_events():
    """Mock storage with sample events for testing."""
    from datetime import datetime

    mock_storage = AsyncMock(spec=AsyncStorageManager)

    # Sample events for testing
    sample_events = [
        Mock(
            event_id="evt_1",
            timestamp=1692800000.0,
            event_type="PreToolUse",
            session_id="sess_1",
            tool_name="Bash",
            tool_input={"command": "ls -la"},
            raw_payload={"test": "data"},
            notification_message=None,
            created_at=datetime(2023, 8, 23, 12, 0, 0),
        ),
        Mock(
            event_id="evt_2",
            timestamp=1692800300.0,
            event_type="PostToolUse",
            session_id="sess_1",
            tool_name="Edit",
            tool_input={"file_path": "test.py"},
            tool_response={"success": True},
            raw_payload={"test": "data"},
            notification_message=None,
            created_at=datetime(2023, 8, 23, 12, 5, 0),
        ),
        Mock(
            event_id="evt_3",
            timestamp=1692800600.0,
            event_type="Notification",
            session_id="sess_2",
            tool_name=None,
            tool_input=None,
            tool_response=None,
            notification_message="Test notification",
            notification_title="Test Title",
            raw_payload={"message": "test"},
            created_at=datetime(2023, 8, 23, 12, 10, 0),
        ),
    ]

    # Add missing attributes to all mocks
    for event in sample_events:
        for attr in ["transcript_path", "cwd", "hook_event_name"]:
            if not hasattr(event, attr):
                setattr(event, attr, None)

    mock_storage.get_events.return_value = sample_events
    mock_storage.initialize.return_value = None
    mock_storage.close.return_value = None

    # Sample stats
    mock_storage.get_overall_stats.return_value = {
        "total_events": 3,
        "total_sessions": 2,
        "pre_tool_use_count": 1,
        "top_tools": [("Bash", 5), ("Edit", 3), ("Write", 2)],
    }

    return mock_storage


class TestQueryListCommand:
    """Tests for query list command."""

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_list_command_default_options(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test list command with default options."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(query_app, ["list"])

        assert result.exit_code == 0
        # Should call get_events with default parameters
        mock_storage_with_events.get_events.assert_called_once_with(
            event_type=None, session_id=None, tool_name=None, limit=20, offset=0
        )

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_list_command_with_filters(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test list command with type filter."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(
            query_app, ["list", "--type", "PreToolUse", "--session", "sess_1", "--tool", "Bash", "--limit", "10"]
        )

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once_with(
            event_type="PreToolUse", session_id="sess_1", tool_name="Bash", limit=10, offset=0
        )

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_list_command_with_pagination(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test list command with pagination."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(query_app, ["list", "--limit", "5", "--offset", "10"])

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once_with(
            event_type=None, session_id=None, tool_name=None, limit=5, offset=10
        )


class TestQueryStatsCommand:
    """Tests for query stats command."""

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_stats_command(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test stats command."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(query_app, ["stats"])

        assert result.exit_code == 0
        mock_storage_with_events.get_overall_stats.assert_called_once()

        # Should display stats in output
        assert "Total Events: 3" in result.stdout
        assert "Total Sessions: 2" in result.stdout
        assert "PreToolUse Events: 1" in result.stdout


class TestQuerySessionCommand:
    """Tests for query session command."""

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_session_command(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test session command with session ID."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(query_app, ["session", "sess_1"])

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once_with(session_id="sess_1", limit=100)

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_session_command_with_limit(self, mock_storage_class, cli_runner, mock_storage_with_events):
        """Test session command with limit option."""
        mock_storage_class.return_value = mock_storage_with_events

        result = cli_runner.invoke(query_app, ["session", "sess_1", "--limit", "5"])

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once_with(session_id="sess_1", limit=5)


class TestQueryExportCommand:
    """Tests for query export command."""

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_export_json(self, mock_storage_class, cli_runner, mock_storage_with_events, tmp_path):
        """Test export command to JSON format."""
        mock_storage_class.return_value = mock_storage_with_events

        output_file = tmp_path / "test_export.json"

        result = cli_runner.invoke(query_app, ["export", "--format", "json", "--output", str(output_file)])

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once()

        # Check that file was created
        assert output_file.exists()

        # Verify JSON content structure
        with open(output_file) as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 3

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_export_csv(self, mock_storage_class, cli_runner, tmp_path):
        """Test export command to CSV format."""
        from datetime import datetime

        # Create a fresh mock for this test
        mock_storage = AsyncMock()
        sample_events = [
            Mock(
                event_id="evt_1",
                timestamp=1692800000.0,
                event_type="PreToolUse",
                session_id="sess_1",
                tool_name="Bash",
                tool_input={"command": "ls -la"},
                tool_response=None,
                notification_message=None,
                notification_title=None,
                raw_payload={"test": "data"},
                created_at=datetime(2023, 8, 23, 12, 0, 0),
                transcript_path=None,
                cwd=None,
                hook_event_name=None,
            )
        ]

        mock_storage.get_events.return_value = sample_events
        mock_storage.initialize.return_value = None
        mock_storage.close.return_value = None
        mock_storage_class.return_value = mock_storage

        output_file = tmp_path / "test_export.csv"

        result = cli_runner.invoke(query_app, ["export", "--format", "csv", "--output", str(output_file)])

        assert result.exit_code == 0
        mock_storage.get_events.assert_called_once()

        # Check that file was created
        assert output_file.exists()

        # Verify CSV has headers and data
        content = output_file.read_text()
        lines = content.strip().split("\n")
        assert len(lines) >= 2  # Header + at least one data row
        assert "event_id" in lines[0]  # CSV headers

    @patch("claude_hooks.cli.query.AsyncStorageManager")
    def test_export_with_filters(self, mock_storage_class, cli_runner, mock_storage_with_events, tmp_path):
        """Test export command with filters."""
        mock_storage_class.return_value = mock_storage_with_events

        output_file = tmp_path / "filtered_export.json"

        result = cli_runner.invoke(
            query_app,
            ["export", "--format", "json", "--output", str(output_file), "--type", "PreToolUse", "--session", "sess_1"],
        )

        assert result.exit_code == 0
        mock_storage_with_events.get_events.assert_called_once_with(
            event_type="PreToolUse", session_id="sess_1", tool_name=None, limit=1000, offset=0
        )
