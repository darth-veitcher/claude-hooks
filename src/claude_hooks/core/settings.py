"""Claude Code settings.json management for hooks installation."""

import json
import os
import shutil
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from structlog import get_logger

logger = get_logger(__name__)


class HookCommand(BaseModel):
    """A single hook command configuration."""

    type: str = Field(..., min_length=1, description="Hook type (e.g., 'command')")
    command: str = Field(..., min_length=1, description="Command to execute")
    timeout: int | None = Field(default=None, ge=1, description="Command timeout in seconds")
    env: dict[str, str] | None = Field(default=None, description="Environment variables")


class HookMatcher(BaseModel):
    """Hook matcher configuration."""

    matcher: str = Field(..., min_length=1, description="Regex pattern to match against")
    hooks: list[HookCommand] = Field(..., min_length=1, description="List of hook commands")


class ClaudeSettings(BaseModel):
    """Claude Code settings.json structure."""

    hooks: dict[str, list[HookMatcher]] | None = Field(default=None, description="Event hooks configuration")
    permissions: dict[str, Any] | None = Field(default=None, description="Permission settings")
    enabledMcpjsonServers: list[str] | None = Field(default=None, description="Enabled MCP servers")


class ClaudeSettingsManager:
    """Manages Claude Code settings.json files for hooks installation.

    Handles both user-level (~/.claude/settings.json) and project-level
    (.claude/settings.json) settings files with atomic operations and backup/restore.
    """

    def __init__(self, project_root: Path | None = None):
        """Initialize the settings manager.

        Args:
            project_root: Project root directory. If None, uses current working directory.
        """
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.user_settings_path = Path.home() / ".claude" / "settings.json"
        self.project_settings_path = self.project_root / ".claude" / "settings.json"

        logger.info(
            "Settings manager initialized",
            project_root=str(self.project_root),
            user_settings=str(self.user_settings_path),
            project_settings=str(self.project_settings_path),
        )

    def _create_backup(self, file_path: Path) -> Path | None:
        """Create a backup of the settings file.

        Args:
            file_path: Path to the file to backup

        Returns:
            Path to the backup file, or None if file doesn't exist
        """
        if not file_path.exists():
            return None

        backup_path = file_path.with_suffix(".json.backup")

        try:
            shutil.copy2(file_path, backup_path)
            logger.info("Settings backup created", original=str(file_path), backup=str(backup_path))
            return backup_path
        except Exception as e:
            logger.error("Failed to create backup", file=str(file_path), error=str(e))
            raise

    def _restore_backup(self, original_path: Path, backup_path: Path | None) -> None:
        """Restore a settings file from backup.

        Args:
            original_path: Path to restore to
            backup_path: Path to backup file, or None if no backup exists
        """
        if not backup_path or not backup_path.exists():
            logger.warning("No backup to restore", original=str(original_path))
            return

        try:
            shutil.copy2(backup_path, original_path)
            logger.info("Settings restored from backup", original=str(original_path), backup=str(backup_path))
        except Exception as e:
            logger.error("Failed to restore backup", original=str(original_path), error=str(e))
            raise

    def _cleanup_backup(self, backup_path: Path | None) -> None:
        """Clean up backup file after successful operation.

        Args:
            backup_path: Path to backup file to remove
        """
        if not backup_path or not backup_path.exists():
            return

        try:
            backup_path.unlink()
            logger.debug("Backup cleaned up", backup=str(backup_path))
        except Exception as e:
            logger.warning("Failed to cleanup backup", backup=str(backup_path), error=str(e))

    def _read_settings(self, file_path: Path) -> ClaudeSettings:
        """Read and validate settings from a JSON file.

        Args:
            file_path: Path to the settings file

        Returns:
            Parsed settings object

        Raises:
            FileNotFoundError: If file doesn't exist
            ValidationError: If file contains invalid JSON or structure
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Settings file not found: {file_path}")

        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)

            settings = ClaudeSettings(**data)
            logger.debug("Settings loaded", file=str(file_path), hooks_count=len(settings.hooks or {}))
            return settings

        except json.JSONDecodeError as e:
            logger.error("Invalid JSON in settings file", file=str(file_path), error=str(e))
            raise ValueError(f"Invalid JSON in {file_path}: {e}") from e
        except Exception as e:
            logger.error("Failed to read settings", file=str(file_path), error=str(e))
            raise

    def _write_settings(self, file_path: Path, settings: ClaudeSettings) -> None:
        """Write settings to a JSON file with atomic operation.

        Args:
            file_path: Path to write settings to
            settings: Settings object to write

        Raises:
            Various exceptions if write operation fails
        """
        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write to temporary file first for atomic operation
        temp_path = file_path.with_suffix(".json.tmp")

        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(settings.model_dump(exclude_none=True), f, indent=2, ensure_ascii=False)

            # Atomic rename
            if os.name == "nt":  # Windows
                if file_path.exists():
                    file_path.unlink()
                temp_path.rename(file_path)
            else:  # Unix-like systems
                temp_path.rename(file_path)

            logger.info("Settings written successfully", file=str(file_path))

        except Exception as e:
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            logger.error("Failed to write settings", file=str(file_path), error=str(e))
            raise

    def read_user_settings(self) -> ClaudeSettings | None:
        """Read user-level settings.

        Returns:
            Settings object if file exists, None otherwise
        """
        try:
            return self._read_settings(self.user_settings_path)
        except FileNotFoundError:
            logger.debug("User settings file not found")
            return None

    def read_project_settings(self) -> ClaudeSettings | None:
        """Read project-level settings.

        Returns:
            Settings object if file exists, None otherwise
        """
        try:
            return self._read_settings(self.project_settings_path)
        except FileNotFoundError:
            logger.debug("Project settings file not found")
            return None

    def read_merged_settings(self) -> ClaudeSettings:
        """Read and merge user and project settings.

        Project settings take precedence over user settings.

        Returns:
            Merged settings object
        """
        user_settings = self.read_user_settings()
        project_settings = self.read_project_settings()

        if not user_settings and not project_settings:
            return ClaudeSettings()

        if not user_settings:
            return project_settings

        if not project_settings:
            return user_settings

        # Merge settings - project takes precedence
        merged_data = user_settings.model_dump(exclude_none=True)
        project_data = project_settings.model_dump(exclude_none=True)

        # Deep merge hooks
        if "hooks" in project_data and "hooks" in merged_data:
            for event_type, matchers in project_data["hooks"].items():
                if event_type in merged_data["hooks"]:
                    # Combine matchers, project overrides user for same matcher patterns
                    user_matchers = {m["matcher"]: m for m in merged_data["hooks"][event_type]}
                    for matcher in matchers:
                        user_matchers[matcher["matcher"]] = matcher
                    merged_data["hooks"][event_type] = list(user_matchers.values())
                else:
                    merged_data["hooks"][event_type] = matchers
        elif "hooks" in project_data:
            merged_data["hooks"] = project_data["hooks"]

        # Override other fields with project values
        for key, value in project_data.items():
            if key != "hooks":
                merged_data[key] = value

        return ClaudeSettings(**merged_data)

    def write_user_settings(self, settings: ClaudeSettings, create_backup: bool = True) -> Path | None:
        """Write user-level settings with backup.

        Args:
            settings: Settings to write
            create_backup: Whether to create a backup before writing

        Returns:
            Path to backup file if created, None otherwise
        """
        backup_path = None
        if create_backup:
            backup_path = self._create_backup(self.user_settings_path)

        try:
            self._write_settings(self.user_settings_path, settings)
            return backup_path
        except Exception:
            if backup_path:
                self._restore_backup(self.user_settings_path, backup_path)
            raise

    def write_project_settings(self, settings: ClaudeSettings, create_backup: bool = True) -> Path | None:
        """Write project-level settings with backup.

        Args:
            settings: Settings to write
            create_backup: Whether to create a backup before writing

        Returns:
            Path to backup file if created, None otherwise
        """
        backup_path = None
        if create_backup:
            backup_path = self._create_backup(self.project_settings_path)

        try:
            self._write_settings(self.project_settings_path, settings)
            return backup_path
        except Exception:
            if backup_path:
                self._restore_backup(self.project_settings_path, backup_path)
            raise

    def add_hooks_to_user_settings(self, event_hooks: dict[str, list[HookMatcher]], merge: bool = True) -> Path | None:
        """Add hooks to user-level settings.

        Args:
            event_hooks: Dictionary of event types to hook matchers
            merge: Whether to merge with existing hooks or replace

        Returns:
            Path to backup file if created
        """
        existing_settings = self.read_user_settings() or ClaudeSettings()

        if merge and existing_settings.hooks:
            # Merge existing hooks
            for event_type, matchers in event_hooks.items():
                if event_type in existing_settings.hooks:
                    # Merge matchers by pattern
                    existing_matchers = {m.matcher: m for m in existing_settings.hooks[event_type]}
                    for matcher in matchers:
                        existing_matchers[matcher.matcher] = matcher
                    existing_settings.hooks[event_type] = list(existing_matchers.values())
                else:
                    existing_settings.hooks[event_type] = matchers
        else:
            # Initialize or replace hooks
            if not existing_settings.hooks:
                existing_settings.hooks = {}
            existing_settings.hooks.update(event_hooks)

        return self.write_user_settings(existing_settings)

    def add_hooks_to_project_settings(
        self, event_hooks: dict[str, list[HookMatcher]], merge: bool = True
    ) -> Path | None:
        """Add hooks to project-level settings.

        Args:
            event_hooks: Dictionary of event types to hook matchers
            merge: Whether to merge with existing hooks or replace

        Returns:
            Path to backup file if created
        """
        existing_settings = self.read_project_settings() or ClaudeSettings()

        if merge and existing_settings.hooks:
            # Merge existing hooks
            for event_type, matchers in event_hooks.items():
                if event_type in existing_settings.hooks:
                    # Merge matchers by pattern
                    existing_matchers = {m.matcher: m for m in existing_settings.hooks[event_type]}
                    for matcher in matchers:
                        existing_matchers[matcher.matcher] = matcher
                    existing_settings.hooks[event_type] = list(existing_matchers.values())
                else:
                    existing_settings.hooks[event_type] = matchers
        else:
            # Initialize or replace hooks
            if not existing_settings.hooks:
                existing_settings.hooks = {}
            existing_settings.hooks.update(event_hooks)

        return self.write_project_settings(existing_settings)

    def remove_claude_hooks(self, scope: str = "user") -> Path | None:
        """Remove all Claude Hooks Framework hooks from settings.

        Args:
            scope: Either 'user' or 'project' to specify which settings to modify

        Returns:
            Path to backup file if created
        """
        if scope == "user":
            settings = self.read_user_settings()
            if not settings:
                return None
        elif scope == "project":
            settings = self.read_project_settings()
            if not settings:
                return None
        else:
            raise ValueError(f"Invalid scope '{scope}'. Must be 'user' or 'project'")

        if not settings.hooks:
            return None

        # Remove hooks that contain 'claude-hooks' command
        hooks_removed = False
        for event_type in list(settings.hooks.keys()):
            matchers = settings.hooks[event_type]
            filtered_matchers = []

            for matcher in matchers:
                filtered_hooks = []
                for hook in matcher.hooks:
                    if "claude-hooks" not in hook.command:
                        filtered_hooks.append(hook)

                if filtered_hooks:
                    filtered_matchers.append(HookMatcher(matcher=matcher.matcher, hooks=filtered_hooks))
                else:
                    hooks_removed = True

            if filtered_matchers:
                settings.hooks[event_type] = filtered_matchers
            else:
                del settings.hooks[event_type]
                hooks_removed = True

        if not hooks_removed:
            logger.info("No Claude Hooks Framework hooks found to remove", scope=scope)
            return None

        # Write updated settings
        if scope == "user":
            return self.write_user_settings(settings)
        else:
            return self.write_project_settings(settings)

    def validate_settings(self, file_path: Path | None = None) -> dict[str, Any]:
        """Validate Claude Code settings structure and content.

        Args:
            file_path: Specific file to validate, or None to validate merged settings

        Returns:
            Dictionary with validation results
        """
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "hooks_count": 0,
            "events_configured": [],
        }

        try:
            if file_path:
                if not file_path.exists():
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"File not found: {file_path}")
                    return validation_result
                settings = self._read_settings(file_path)
            else:
                settings = self.read_merged_settings()

            if settings.hooks:
                validation_result["events_configured"] = list(settings.hooks.keys())

                for event_type, matchers in settings.hooks.items():
                    for matcher in matchers:
                        validation_result["hooks_count"] += len(matcher.hooks)

                        # Validate matcher pattern
                        try:
                            import re

                            re.compile(matcher.matcher)
                        except re.error as e:
                            validation_result["errors"].append(
                                f"Invalid regex pattern '{matcher.matcher}' in {event_type}: {e}"
                            )
                            validation_result["valid"] = False

                        # Validate hook commands
                        for hook in matcher.hooks:
                            if hook.type != "command":
                                validation_result["warnings"].append(
                                    f"Non-command hook type '{hook.type}' may not be supported"
                                )

                            if not hook.command.strip():
                                validation_result["errors"].append(
                                    f"Empty command in {event_type} matcher '{matcher.matcher}'"
                                )
                                validation_result["valid"] = False

            logger.info(
                "Settings validation completed",
                valid=validation_result["valid"],
                errors_count=len(validation_result["errors"]),
                warnings_count=len(validation_result["warnings"]),
                hooks_count=validation_result["hooks_count"],
            )

        except Exception as e:
            validation_result["valid"] = False
            validation_result["errors"].append(f"Validation failed: {e}")
            logger.error("Settings validation failed", error=str(e))

        return validation_result

    def list_installed_hooks(self) -> dict[str, Any]:
        """List all currently installed hooks.

        Returns:
            Dictionary with hook information
        """
        user_settings = self.read_user_settings()
        project_settings = self.read_project_settings()

        result = {
            "user_hooks": {},
            "project_hooks": {},
            "total_hooks": 0,
            "claude_hooks_count": 0,
        }

        # Process user settings
        if user_settings and user_settings.hooks:
            for event_type, matchers in user_settings.hooks.items():
                result["user_hooks"][event_type] = []
                for matcher in matchers:
                    for hook in matcher.hooks:
                        hook_info = {
                            "matcher": matcher.matcher,
                            "command": hook.command,
                            "type": hook.type,
                            "is_claude_hooks": "claude-hooks" in hook.command,
                        }
                        result["user_hooks"][event_type].append(hook_info)
                        result["total_hooks"] += 1
                        if hook_info["is_claude_hooks"]:
                            result["claude_hooks_count"] += 1

        # Process project settings
        if project_settings and project_settings.hooks:
            for event_type, matchers in project_settings.hooks.items():
                result["project_hooks"][event_type] = []
                for matcher in matchers:
                    for hook in matcher.hooks:
                        hook_info = {
                            "matcher": matcher.matcher,
                            "command": hook.command,
                            "type": hook.type,
                            "is_claude_hooks": "claude-hooks" in hook.command,
                        }
                        result["project_hooks"][event_type].append(hook_info)
                        result["total_hooks"] += 1
                        if hook_info["is_claude_hooks"]:
                            result["claude_hooks_count"] += 1

        return result

    def cleanup_backup_files(self, max_age_days: int = 7) -> int:
        """Clean up old backup files.

        Args:
            max_age_days: Maximum age of backup files to keep

        Returns:
            Number of backup files removed
        """
        import time

        removed_count = 0
        cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)

        # Check both user and project directories
        for settings_dir in [self.user_settings_path.parent, self.project_settings_path.parent]:
            if not settings_dir.exists():
                continue

            for backup_file in settings_dir.glob("*.json.backup"):
                try:
                    if backup_file.stat().st_mtime < cutoff_time:
                        backup_file.unlink()
                        removed_count += 1
                        logger.debug("Removed old backup", file=str(backup_file))
                except Exception as e:
                    logger.warning("Failed to remove backup", file=str(backup_file), error=str(e))

        if removed_count > 0:
            logger.info("Cleaned up backup files", removed_count=removed_count, max_age_days=max_age_days)

        return removed_count
