"""Tests for main CLI commands."""

from unittest.mock import AsyncMock, MagicMock, patch

from typer.testing import CliRunner

from claude_hooks.cli.main import app


class TestMainCallback:
    """Tests for main callback function."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()

    @patch("claude_hooks.cli.main.setup_logging")
    def test_version_flag(self, _mock_setup_logging):
        """Test --version flag shows version and exits."""
        with patch("claude_hooks.core.storage.AsyncStorageManager") as mock_storage_class:
            mock_storage = MagicMock()
            mock_storage.database_url = "sqlite:///test.db"
            mock_storage.initialize = MagicMock()
            mock_storage.get_overall_stats = MagicMock(
                return_value={"total_events": 0, "total_sessions": 0, "pre_tool_use_count": 0, "top_tools": []}
            )
            mock_storage.close = MagicMock()
            mock_storage_class.return_value = mock_storage

            result = self.runner.invoke(app, ["--version", "status"])

            # Should output version before proceeding
            assert "claude-hooks 0.1.0" in result.output

    @patch("claude_hooks.cli.main.setup_logging")
    def test_debug_flag(self, mock_setup_logging):
        """Test --debug flag enables debug logging."""
        # Use status command to trigger callback with actual command execution
        with patch("claude_hooks.core.storage.AsyncStorageManager") as mock_storage_class:
            mock_storage = MagicMock()
            mock_storage.database_url = "sqlite:///test.db"
            mock_storage.initialize = MagicMock()
            mock_storage.get_overall_stats = MagicMock(
                return_value={"total_events": 0, "total_sessions": 0, "pre_tool_use_count": 0, "top_tools": []}
            )
            mock_storage.close = MagicMock()
            mock_storage_class.return_value = mock_storage

            self.runner.invoke(app, ["--debug", "status"])

            # Should have been called during callback execution
            mock_setup_logging.assert_called_once_with(level="DEBUG", format_type="json")

    @patch("claude_hooks.cli.main.setup_logging")
    def test_log_format_flag(self, mock_setup_logging):
        """Test --log-format flag sets format type."""
        with patch("claude_hooks.core.storage.AsyncStorageManager") as mock_storage_class:
            mock_storage = MagicMock()
            mock_storage.database_url = "sqlite:///test.db"
            mock_storage.initialize = MagicMock()
            mock_storage.get_overall_stats = MagicMock(
                return_value={"total_events": 0, "total_sessions": 0, "pre_tool_use_count": 0, "top_tools": []}
            )
            mock_storage.close = MagicMock()
            mock_storage_class.return_value = mock_storage

            self.runner.invoke(app, ["--log-format", "text", "status"])

            mock_setup_logging.assert_called_once_with(level="INFO", format_type="text")

    @patch("claude_hooks.cli.main.setup_logging")
    def test_default_logging(self, mock_setup_logging):
        """Test default logging configuration."""
        with patch("claude_hooks.core.storage.AsyncStorageManager") as mock_storage_class:
            mock_storage = MagicMock()
            mock_storage.database_url = "sqlite:///test.db"
            mock_storage.initialize = MagicMock()
            mock_storage.get_overall_stats = MagicMock(
                return_value={"total_events": 0, "total_sessions": 0, "pre_tool_use_count": 0, "top_tools": []}
            )
            mock_storage.close = MagicMock()
            mock_storage_class.return_value = mock_storage

            self.runner.invoke(app, ["status"])

            mock_setup_logging.assert_called_once_with(level="INFO", format_type="json")


class TestInitCommand:
    """Tests for init command."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_init_success(self, mock_storage_class):
        """Test successful initialization."""
        # Mock storage instance
        mock_storage = AsyncMock()
        mock_storage.database_url = "sqlite:///test.db"
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["init"])

        assert result.exit_code == 0
        assert "✅ Claude Hooks Framework initialized successfully!" in result.output
        assert "📁 Database: sqlite:///test.db" in result.output

        mock_storage_class.assert_called_once_with(None)
        mock_storage.initialize.assert_called_once()
        mock_storage.close.assert_called_once()

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_init_with_custom_db(self, mock_storage_class):
        """Test initialization with custom database URL."""
        mock_storage = AsyncMock()
        mock_storage.database_url = "postgresql://localhost/test"
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["init", "--db", "postgresql://localhost/test"])

        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with("postgresql://localhost/test")

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_init_failure(self, mock_storage_class):
        """Test initialization failure."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Database connection failed")
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["init"])

        assert result.exit_code == 1
        assert "❌ Initialization failed: Database connection failed" in result.output
        mock_storage.close.assert_called_once()  # Should still clean up


class TestStatusCommand:
    """Tests for status command."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_status_success(self, mock_storage_class):
        """Test successful status check."""
        mock_storage = AsyncMock()
        mock_storage.database_url = "sqlite:///test.db"
        mock_storage.get_overall_stats.return_value = {
            "total_events": 42,
            "total_sessions": 5,
            "pre_tool_use_count": 20,
            "top_tools": [("Bash", 15), ("Edit", 10), ("Read", 7)],
        }
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["status"])

        assert result.exit_code == 0
        assert "🔍 Claude Hooks Framework Status" in result.output
        assert "📁 Database: sqlite:///test.db" in result.output
        assert "📊 Total Events: 42" in result.output
        assert "🔗 Total Sessions: 5" in result.output
        assert "🔧 PreToolUse Events: 20" in result.output
        assert "🛠️  Top Tools:" in result.output
        assert "Bash: 15 uses" in result.output
        assert "Edit: 10 uses" in result.output
        assert "Read: 7 uses" in result.output
        assert "✅ Framework is operational" in result.output

        mock_storage_class.assert_called_once_with(None)
        mock_storage.initialize.assert_called_once()
        mock_storage.get_overall_stats.assert_called_once()
        mock_storage.close.assert_called_once()

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_status_with_custom_db(self, mock_storage_class):
        """Test status with custom database URL."""
        mock_storage = AsyncMock()
        mock_storage.database_url = "postgresql://localhost/test"
        mock_storage.get_overall_stats.return_value = {
            "total_events": 0,
            "total_sessions": 0,
            "pre_tool_use_count": 0,
            "top_tools": [],
        }
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["status", "--db", "postgresql://localhost/test"])

        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with("postgresql://localhost/test")

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_status_no_top_tools(self, mock_storage_class):
        """Test status with no top tools."""
        mock_storage = AsyncMock()
        mock_storage.database_url = "sqlite:///empty.db"
        mock_storage.get_overall_stats.return_value = {
            "total_events": 0,
            "total_sessions": 0,
            "pre_tool_use_count": 0,
            "top_tools": [],
        }
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["status"])

        assert result.exit_code == 0
        assert "📊 Total Events: 0" in result.output
        assert "🛠️  Top Tools:" not in result.output  # Should not show empty section

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_status_failure(self, mock_storage_class):
        """Test status check failure."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Cannot connect to database")
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["status"])

        assert result.exit_code == 1
        assert "❌ Status check failed: Cannot connect to database" in result.output
        assert "💡 Try running 'claude-hooks init' first" in result.output
        mock_storage.close.assert_called_once()  # Should still clean up

    @patch("claude_hooks.core.storage.AsyncStorageManager")
    def test_status_stats_failure(self, mock_storage_class):
        """Test status when stats retrieval fails."""
        mock_storage = AsyncMock()
        mock_storage.get_overall_stats.side_effect = Exception("Stats query failed")
        mock_storage_class.return_value = mock_storage

        result = self.runner.invoke(app, ["status"])

        assert result.exit_code == 1
        assert "❌ Status check failed: Stats query failed" in result.output


class TestAppIntegration:
    """Tests for app integration and structure."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()

    def test_app_help(self):
        """Test main app help message."""
        result = self.runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "Claude Hooks Framework" in result.output
        assert "Capture and analyze Claude Code lifecycle events" in result.output
        assert "capture" in result.output  # Subcommand should be listed
        assert "init" in result.output
        assert "status" in result.output

    def test_capture_subcommand_available(self):
        """Test that capture subcommand is properly integrated."""
        result = self.runner.invoke(app, ["capture", "--help"])

        assert result.exit_code == 0
        assert "pre-tool-use" in result.output
        assert "post-tool-use" in result.output
        assert "notification" in result.output
        assert "session-start" in result.output

    def test_invalid_command(self):
        """Test handling of invalid commands."""
        result = self.runner.invoke(app, ["invalid-command"])

        assert result.exit_code != 0  # Should fail
        assert "No such command" in result.output or "Usage:" in result.output
