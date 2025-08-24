"""Tests for configuration module."""

from pathlib import Path

import pytest

from claude_hooks.core.config import ClaudeHooksConfig, DatabaseConfig


class TestDatabaseConfig:
    """Tests for DatabaseConfig."""

    def test_default_database_config(self):
        """Test default database configuration."""
        config = DatabaseConfig()

        assert config.url == "sqlite+aiosqlite:///claude_events.db"
        assert config.pool_size == 10
        assert config.max_overflow == 20
        assert config.pool_timeout == 30
        assert config.echo_sql is False

    def test_database_config_from_env(self, monkeypatch):
        """Test database configuration from environment variables."""
        monkeypatch.setenv("CLAUDE_HOOKS_DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/test")
        monkeypatch.setenv("CLAUDE_HOOKS_DB_POOL_SIZE", "5")
        monkeypatch.setenv("CLAUDE_HOOKS_DB_ECHO_SQL", "true")

        config = DatabaseConfig()

        assert config.url == "postgresql+asyncpg://user:pass@localhost:5432/test"
        assert config.pool_size == 5
        assert config.echo_sql is True

    def test_database_config_validation(self):
        """Test database configuration validation."""
        # Test invalid pool size
        with pytest.raises(ValueError):
            DatabaseConfig(pool_size=0)

        # Test invalid pool timeout
        with pytest.raises(ValueError):
            DatabaseConfig(pool_timeout=-1)

        # Test valid configuration
        config = DatabaseConfig(pool_size=5, pool_timeout=10)
        assert config.pool_size == 5
        assert config.pool_timeout == 10


class TestClaudeHooksConfig:
    """Tests for ClaudeHooksConfig."""

    def test_default_config(self):
        """Test default configuration."""
        config = ClaudeHooksConfig()

        assert config.debug is False
        assert config.log_level == "INFO"
        assert config.log_format == "json"
        assert isinstance(config.database, DatabaseConfig)

    def test_config_from_env(self, monkeypatch):
        """Test configuration from environment variables."""
        monkeypatch.setenv("CLAUDE_HOOKS_DEBUG", "true")
        monkeypatch.setenv("CLAUDE_HOOKS_LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("CLAUDE_HOOKS_LOG_FORMAT", "text")

        config = ClaudeHooksConfig()

        assert config.debug is True
        assert config.log_level == "DEBUG"
        assert config.log_format == "text"

    def test_config_load_from_file(self, tmp_path):
        """Test loading configuration from file."""
        config_file = tmp_path / "config.yml"
        config_file.write_text("""
debug: true
log_level: DEBUG
database:
  url: "sqlite+aiosqlite:///test.db"
  pool_size: 5
""")

        config = ClaudeHooksConfig.load_from_file(config_file)

        assert config.debug is True
        assert config.log_level == "DEBUG"
        assert config.database.url == "sqlite+aiosqlite:///test.db"
        assert config.database.pool_size == 5

    def test_config_file_not_found(self):
        """Test handling of missing config file."""
        non_existent_file = Path("non_existent.yml")

        with pytest.raises(FileNotFoundError):
            ClaudeHooksConfig.load_from_file(non_existent_file)

    def test_config_validation(self):
        """Test configuration validation."""
        # Test invalid log level
        with pytest.raises(ValueError):
            ClaudeHooksConfig(log_level="INVALID")

        # Test valid configuration
        config = ClaudeHooksConfig(log_level="DEBUG", debug=True)
        assert config.log_level == "DEBUG"
        assert config.debug is True

    def test_config_property_access(self):
        """Test property access for common configurations."""
        config = ClaudeHooksConfig()

        # Test database URL access
        assert config.database_url == config.database.url

        # Test is_development property
        config.debug = True
        assert config.is_development is True

        config.debug = False
        assert config.is_development is False
