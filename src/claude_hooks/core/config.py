"""Configuration management for Claude Hooks Framework."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    """Database configuration settings."""

    model_config = SettingsConfigDict(
        env_prefix="CLAUDE_HOOKS_DB_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    url: str = Field(default="sqlite+aiosqlite:///claude_events.db", description="Database connection URL")
    pool_size: int = Field(default=10, description="Connection pool size", gt=0)
    max_overflow: int = Field(default=20, description="Max overflow connections", ge=0)
    pool_timeout: int = Field(default=30, description="Pool timeout in seconds", ge=0)
    echo_sql: bool = Field(default=False, description="Echo SQL statements for debugging")


class ClaudeHooksConfig(BaseSettings):
    """Main configuration for Claude Hooks Framework."""

    model_config = SettingsConfigDict(
        env_prefix="CLAUDE_HOOKS_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application settings
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", description="Logging level"
    )
    log_format: Literal["json", "text"] = Field(default="json", description="Log output format")

    # Database configuration
    database: DatabaseConfig = Field(default_factory=DatabaseConfig, description="Database configuration")

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()

    @classmethod
    def load_from_file(cls, config_path: Path) -> "ClaudeHooksConfig":
        """Load configuration from YAML file.

        Args:
            config_path: Path to the YAML configuration file

        Returns:
            ClaudeHooksConfig: Loaded configuration

        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the config file is invalid YAML

        Example:
            ```python
            config = ClaudeHooksConfig.load_from_file(Path("config.yml"))
            ```
        """
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, encoding="utf-8") as f:
            config_data = yaml.safe_load(f)

        return cls(**config_data)

    @property
    def database_url(self) -> str:
        """Get database URL for convenience."""
        return self.database.url

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.debug
