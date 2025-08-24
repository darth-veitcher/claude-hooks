"""Tests for setup CLI commands."""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from typer.testing import CliRunner

from claude_hooks.cli.setup import app as setup_app
from claude_hooks.core.storage import AsyncStorageManager


@pytest.fixture
def cli_runner():
    """Create CLI test runner."""
    return CliRunner()


@pytest.fixture
def mock_storage():
    """Mock storage for testing."""
    mock_storage = AsyncMock(spec=AsyncStorageManager)
    mock_storage.initialize.return_value = None
    mock_storage.close.return_value = None
    mock_storage.get_overall_stats.return_value = {
        "total_events": 0,
        "total_sessions": 0,
        "pre_tool_use_count": 0,
        "top_tools": [],
    }
    mock_storage.get_events.return_value = []
    mock_storage.database_url = "sqlite+aiosqlite:///:memory:"
    return mock_storage


class TestSetupInitCommand:
    """Tests for setup init command."""

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_init_command_success(self, mock_storage_class, cli_runner, mock_storage):
        """Test successful init command."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["init"])

        assert result.exit_code == 0
        assert "✅ Claude Hooks initialized successfully" in result.stdout
        mock_storage.initialize.assert_called_once()
        mock_storage.close.assert_called_once()

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_init_command_with_custom_db(self, mock_storage_class, cli_runner, mock_storage):
        """Test init command with custom database URL."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["init", "--db", "postgresql://user:pass@host/db"])

        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with("postgresql://user:pass@host/db")

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_init_command_failure(self, mock_storage_class, cli_runner):
        """Test init command failure handling."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Database connection failed")
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["init"])

        assert result.exit_code == 1
        assert "❌ Initialization failed" in result.stdout


class TestSetupValidateCommand:
    """Tests for setup validate command."""

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_validate_command_success(self, mock_storage_class, cli_runner, mock_storage):
        """Test successful validate command."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["validate"])

        assert result.exit_code == 0
        assert "✅ Configuration is valid" in result.stdout
        mock_storage.initialize.assert_called_once()

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_validate_command_failure(self, mock_storage_class, cli_runner):
        """Test validate command with invalid configuration."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Invalid database URL")
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["validate"])

        assert result.exit_code == 1
        assert "❌ Configuration validation failed" in result.stdout


class TestSetupTestConnectionCommand:
    """Tests for setup test-connection command."""

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_test_connection_success(self, mock_storage_class, cli_runner, mock_storage):
        """Test successful connection test."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["test-connection"])

        assert result.exit_code == 0
        assert "✅ Database connection successful" in result.stdout
        mock_storage.initialize.assert_called_once()
        mock_storage.get_overall_stats.assert_called_once()

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_test_connection_failure(self, mock_storage_class, cli_runner):
        """Test connection test failure."""
        mock_storage = AsyncMock()
        mock_storage.initialize.side_effect = Exception("Connection timeout")
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["test-connection"])

        assert result.exit_code == 1
        assert "❌ Database connection failed" in result.stdout

    @patch("claude_hooks.cli.setup.AsyncStorageManager")
    def test_test_connection_custom_db(self, mock_storage_class, cli_runner, mock_storage):
        """Test connection test with custom database URL."""
        mock_storage_class.return_value = mock_storage

        result = cli_runner.invoke(setup_app, ["test-connection", "--db", "postgresql://test:test@localhost/testdb"])

        assert result.exit_code == 0
        mock_storage_class.assert_called_once_with("postgresql://test:test@localhost/testdb")


class TestSetupMigrateCommand:
    """Tests for setup migrate command."""

    @patch("claude_hooks.cli.setup.Path")
    @patch("claude_hooks.cli.setup.subprocess.run")
    def test_migrate_command_success(self, mock_subprocess, mock_path_class, cli_runner):
        """Test successful migrate command."""
        # Mock alembic directory existence
        mock_path_class.return_value.exists.return_value = True

        # Mock successful subprocess run
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "Running upgrade"
        mock_subprocess.return_value = mock_result

        result = cli_runner.invoke(setup_app, ["migrate"])

        assert result.exit_code == 0
        assert "✅ Database migration completed" in result.stdout
        mock_subprocess.assert_called_once()

    @patch("claude_hooks.cli.setup.Path")
    @patch("claude_hooks.cli.setup.subprocess.run")
    def test_migrate_command_failure(self, mock_subprocess, mock_path_class, cli_runner):
        """Test migrate command failure."""
        # Mock alembic directory existence
        mock_path_class.return_value.exists.return_value = True

        # Mock failed subprocess run
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stderr = "Migration failed"
        mock_subprocess.return_value = mock_result

        result = cli_runner.invoke(setup_app, ["migrate"])

        assert result.exit_code == 1
        assert "❌ Migration failed" in result.stdout

    @patch("claude_hooks.cli.setup.Path")
    def test_migrate_command_no_alembic(self, mock_path_class, cli_runner):
        """Test migrate command when alembic directory doesn't exist."""
        mock_path_class.return_value.exists.return_value = False

        result = cli_runner.invoke(setup_app, ["migrate"])

        assert result.exit_code == 1
        assert "❌ Alembic not configured" in result.stdout

    @patch("claude_hooks.cli.setup.Path")
    @patch("claude_hooks.cli.setup.subprocess.run")
    def test_migrate_command_with_revision(self, mock_subprocess, mock_path_class, cli_runner):
        """Test migrate command with specific revision."""
        mock_path_class.return_value.exists.return_value = True

        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "Running upgrade"
        mock_subprocess.return_value = mock_result

        result = cli_runner.invoke(setup_app, ["migrate", "--revision", "abc123"])

        assert result.exit_code == 0
        # Check that the revision was passed to alembic
        call_args = mock_subprocess.call_args[0][0]
        assert "abc123" in call_args
