"""Tests for CLI capture commands."""

import json
from unittest.mock import patch

import pytest
from click.exceptions import Exit
from typer.testing import CliRunner

from claude_hooks.cli.capture import app, read_stdin_json
from claude_hooks.core.events import ClaudeEvent


class TestReadStdinJson:
    """Tests for read_stdin_json function."""

    @patch("sys.stdin")
    def test_read_valid_json(self, mock_stdin):
        """Test reading valid JSON from stdin."""
        test_data = {"session_id": "test_123", "tool_name": "Bash"}
        mock_stdin.read.return_value = json.dumps(test_data)
        mock_stdin.isatty.return_value = False

        result = read_stdin_json()

        assert result == test_data

    @patch("sys.stdin")
    def test_read_empty_input(self, mock_stdin):
        """Test handling empty input from stdin."""
        mock_stdin.read.return_value = ""
        mock_stdin.isatty.return_value = False

        with pytest.raises(Exit):
            read_stdin_json()

    @patch("sys.stdin")
    def test_read_invalid_json(self, mock_stdin):
        """Test handling invalid JSON from stdin."""
        mock_stdin.read.return_value = "{invalid json"
        mock_stdin.isatty.return_value = False

        with pytest.raises(Exit):
            read_stdin_json()

    @patch("sys.stdin")
    def test_read_from_tty(self, mock_stdin):
        """Test handling when stdin is a TTY (no piped data)."""
        mock_stdin.isatty.return_value = True

        with pytest.raises(Exit):
            read_stdin_json()


class TestCaptureCommands:
    """Tests for CLI capture commands."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()

    @patch("claude_hooks.cli.capture._capture_event_async")
    def test_capture_pre_tool_use(self, mock_capture):
        """Test pre-tool-use command."""
        mock_capture.return_value = None

        result = self.runner.invoke(app, ["pre-tool-use"])

        assert result.exit_code == 0
        mock_capture.assert_called_once_with("PreToolUse", None)

    @patch("claude_hooks.cli.capture._capture_event_async")
    def test_capture_pre_tool_use_with_db_option(self, mock_capture):
        """Test pre-tool-use command with database option."""
        mock_capture.return_value = None

        result = self.runner.invoke(app, ["pre-tool-use", "--db", "sqlite:///test.db"])

        assert result.exit_code == 0
        mock_capture.assert_called_once_with("PreToolUse", "sqlite:///test.db")

    @patch("claude_hooks.cli.capture._capture_event_async")
    def test_capture_post_tool_use(self, mock_capture):
        """Test post-tool-use command."""
        mock_capture.return_value = None

        result = self.runner.invoke(app, ["post-tool-use"])

        assert result.exit_code == 0
        mock_capture.assert_called_once_with("PostToolUse", None)

    @patch("claude_hooks.cli.capture._capture_event_async")
    def test_capture_notification(self, mock_capture):
        """Test notification command."""
        mock_capture.return_value = None

        result = self.runner.invoke(app, ["notification"])

        assert result.exit_code == 0
        mock_capture.assert_called_once_with("Notification", None)

    @patch("claude_hooks.cli.capture._capture_event_async")
    def test_capture_session_start(self, mock_capture):
        """Test session-start command."""
        mock_capture.return_value = None

        result = self.runner.invoke(app, ["session-start"])

        assert result.exit_code == 0
        mock_capture.assert_called_once_with("SessionStart", None)


@pytest.mark.asyncio
class TestCaptureEventAsync:
    """Tests for the async event capture function."""

    @patch("claude_hooks.cli.capture.read_stdin_json")
    async def test_capture_event_success(self, mock_read_stdin):
        """Test successful event capture."""
        from claude_hooks.cli.capture import _capture_event_async

        # Mock stdin data
        raw_data = {
            "session_id": "test_session_123",
            "transcript_path": "/tmp/test.jsonl",
            "cwd": "/project",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
        }
        mock_read_stdin.return_value = raw_data

        # Use a file-based database for testing so we can verify the data
        db_path = "sqlite+aiosqlite:///test_capture.db"

        try:
            # Capture event
            await _capture_event_async("PreToolUse", db_path)

            # Create a new storage instance to verify the event was stored
            from claude_hooks.core.storage import AsyncStorageManager

            verification_storage = AsyncStorageManager(db_path)
            await verification_storage.initialize()

            events = await verification_storage.get_events(event_type="PreToolUse")
            assert len(events) == 1

            stored_event = events[0]
            assert stored_event.event_type == "PreToolUse"
            assert stored_event.session_id == "test_session_123"
            assert stored_event.tool_name == "Bash"

            await verification_storage.close()

        finally:
            # Clean up test database file
            import os

            if os.path.exists("test_capture.db"):
                os.unlink("test_capture.db")

    @patch("claude_hooks.cli.capture.read_stdin_json")
    async def test_capture_event_invalid_data(self, mock_read_stdin):
        """Test capture with invalid event data."""
        from claude_hooks.cli.capture import _capture_event_async

        # Mock invalid data
        raw_data = {"invalid": "data"}
        mock_read_stdin.return_value = raw_data

        # Should raise SystemExit due to validation error
        with pytest.raises(Exit):
            await _capture_event_async("PreToolUse", "sqlite+aiosqlite:///:memory:")

    @patch("claude_hooks.cli.capture.read_stdin_json")
    async def test_capture_notification_event(self, mock_read_stdin):
        """Test capturing notification events."""
        from claude_hooks.cli.capture import _capture_event_async

        # Mock notification data
        raw_data = {
            "session_id": "notification_session",
            "transcript_path": "/tmp/notify.jsonl",
            "hook_event_name": "Notification",
            "message": "Task completed successfully",
        }
        mock_read_stdin.return_value = raw_data

        # Use a file-based database for testing
        db_path = "sqlite+aiosqlite:///test_notification.db"

        try:
            # Capture event
            await _capture_event_async("Notification", db_path)

            # Verify event was stored
            from claude_hooks.core.storage import AsyncStorageManager

            verification_storage = AsyncStorageManager(db_path)
            await verification_storage.initialize()

            events = await verification_storage.get_events(event_type="Notification")
            assert len(events) == 1

            stored_event = events[0]
            assert stored_event.event_type == "Notification"
            assert stored_event.notification_message == "Task completed successfully"

            await verification_storage.close()

        finally:
            import os

            if os.path.exists("test_notification.db"):
                os.unlink("test_notification.db")

    @patch("claude_hooks.cli.capture.read_stdin_json")
    async def test_capture_session_start_event(self, mock_read_stdin):
        """Test capturing session start events."""
        from claude_hooks.cli.capture import _capture_event_async

        # Mock session start data
        raw_data = {
            "session_id": "new_session_789",
            "transcript_path": "/tmp/new.jsonl",
            "cwd": "/new_project",
            "hook_event_name": "SessionStart",
            "source": "startup",
        }
        mock_read_stdin.return_value = raw_data

        # Use a file-based database for testing
        db_path = "sqlite+aiosqlite:///test_session_start.db"

        try:
            # Capture event
            await _capture_event_async("SessionStart", db_path)

            # Verify event was stored
            from claude_hooks.core.storage import AsyncStorageManager

            verification_storage = AsyncStorageManager(db_path)
            await verification_storage.initialize()

            events = await verification_storage.get_events(event_type="SessionStart")
            assert len(events) == 1

            stored_event = events[0]
            assert stored_event.event_type == "SessionStart"
            assert stored_event.session_id == "new_session_789"
            # Note: source field is part of the raw_payload, not a separate column

            await verification_storage.close()

        finally:
            import os

            if os.path.exists("test_session_start.db"):
                os.unlink("test_session_start.db")

    async def test_capture_with_sample_events(self, sample_events):
        """Test capturing with sample event data."""
        from claude_hooks.core.storage import AsyncStorageManager
        from claude_hooks.utils.json_utils import parse_event_payload

        storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
        await storage.initialize()

        try:
            # Store events directly instead of using _capture_event_async
            # to avoid creating separate storage instances
            for event_type, raw_data in [
                ("PreToolUse", sample_events["pre_tool_use_event"]),
                ("PostToolUse", sample_events["post_tool_use_event"]),
                ("Notification", sample_events["notification_event"]),
                ("SessionStart", sample_events["session_start_event"]),
            ]:
                payload = parse_event_payload(event_type, raw_data)
                event = ClaudeEvent(event_type=event_type, payload=payload, raw_payload=raw_data)
                await storage.store_event(event)

            # Verify all events were stored
            all_events = await storage.get_events()
            assert len(all_events) == 4

            # Check event types
            event_types = [e.event_type for e in all_events]
            assert "PreToolUse" in event_types
            assert "PostToolUse" in event_types
            assert "Notification" in event_types
            assert "SessionStart" in event_types

        finally:
            await storage.close()
