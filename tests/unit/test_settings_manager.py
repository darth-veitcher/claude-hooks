"""Tests for Claude Code settings manager."""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from claude_hooks.core.settings import (
    ClaudeSettings,
    ClaudeSettingsManager,
    HookCommand,
    HookMatcher,
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def settings_manager(temp_dir):
    """Create a settings manager with temporary paths."""
    user_claude_dir = temp_dir / "user" / ".claude"
    project_claude_dir = temp_dir / "project" / ".claude"

    user_claude_dir.mkdir(parents=True)
    project_claude_dir.mkdir(parents=True)

    manager = ClaudeSettingsManager(project_root=temp_dir / "project")

    # Override paths for testing
    manager.user_settings_path = user_claude_dir / "settings.json"
    manager.project_settings_path = project_claude_dir / "settings.json"

    return manager


@pytest.fixture
def sample_hook_command():
    """Sample hook command for testing."""
    return HookCommand(
        type="command",
        command='claude-hooks capture pre-tool-use --db "sqlite+aiosqlite:///events.db"',
        timeout=5,
        env={"CLAUDE_HOOKS_DATABASE_URL": "sqlite+aiosqlite:///events.db"},
    )


@pytest.fixture
def sample_hook_matcher(sample_hook_command):
    """Sample hook matcher for testing."""
    return HookMatcher(matcher=".*", hooks=[sample_hook_command])


@pytest.fixture
def sample_settings(sample_hook_matcher):
    """Sample settings for testing."""
    return ClaudeSettings(
        hooks={"PreToolUse": [sample_hook_matcher]},
        permissions={"allow": ["test"]},
        enabledMcpjsonServers=["test-server"],
    )


class TestHookCommand:
    """Test the HookCommand model."""

    def test_valid_hook_command(self):
        """Test creating a valid hook command."""
        command = HookCommand(type="command", command="test-command", timeout=10, env={"TEST": "value"})

        assert command.type == "command"
        assert command.command == "test-command"
        assert command.timeout == 10
        assert command.env == {"TEST": "value"}

    def test_hook_command_minimal(self):
        """Test creating a minimal hook command."""
        command = HookCommand(type="command", command="test")

        assert command.type == "command"
        assert command.command == "test"
        assert command.timeout is None
        assert command.env is None

    def test_hook_command_validation(self):
        """Test hook command validation."""
        with pytest.raises(ValidationError):
            HookCommand(type="", command="test")  # Empty type

        with pytest.raises(ValidationError):
            HookCommand(type="command", command="")  # Empty command


class TestHookMatcher:
    """Test the HookMatcher model."""

    def test_valid_hook_matcher(self, sample_hook_command):
        """Test creating a valid hook matcher."""
        matcher = HookMatcher(matcher=".*", hooks=[sample_hook_command])

        assert matcher.matcher == ".*"
        assert len(matcher.hooks) == 1
        assert matcher.hooks[0] == sample_hook_command

    def test_hook_matcher_validation(self):
        """Test hook matcher validation."""
        with pytest.raises(ValidationError):
            HookMatcher(matcher="", hooks=[])  # Empty matcher

        with pytest.raises(ValidationError):
            HookMatcher(matcher=".*", hooks=[])  # Empty hooks list


class TestClaudeSettings:
    """Test the ClaudeSettings model."""

    def test_empty_settings(self):
        """Test creating empty settings."""
        settings = ClaudeSettings()

        assert settings.hooks is None
        assert settings.permissions is None
        assert settings.enabledMcpjsonServers is None

    def test_full_settings(self, sample_hook_matcher):
        """Test creating full settings."""
        settings = ClaudeSettings(
            hooks={"PreToolUse": [sample_hook_matcher]},
            permissions={"allow": ["test"]},
            enabledMcpjsonServers=["server1"],
        )

        assert "PreToolUse" in settings.hooks
        assert settings.hooks["PreToolUse"][0] == sample_hook_matcher
        assert settings.permissions == {"allow": ["test"]}
        assert settings.enabledMcpjsonServers == ["server1"]


class TestClaudeSettingsManager:
    """Test the ClaudeSettingsManager class."""

    def test_initialization(self, temp_dir):
        """Test settings manager initialization."""
        project_root = temp_dir / "project"
        manager = ClaudeSettingsManager(project_root)

        assert manager.project_root == project_root
        assert str(manager.user_settings_path).endswith(".claude/settings.json")
        assert str(manager.project_settings_path).endswith("project/.claude/settings.json")

    def test_initialization_default(self):
        """Test settings manager initialization with default paths."""
        with patch.object(Path, "cwd") as mock_cwd:
            mock_cwd.return_value = Path("/test/project")
            manager = ClaudeSettingsManager()

            assert manager.project_root == Path("/test/project")
            assert str(manager.project_settings_path).endswith("project/.claude/settings.json")

    def test_read_nonexistent_settings(self, settings_manager):
        """Test reading non-existent settings files."""
        user_settings = settings_manager.read_user_settings()
        project_settings = settings_manager.read_project_settings()

        assert user_settings is None
        assert project_settings is None

    def test_read_merged_settings_empty(self, settings_manager):
        """Test reading merged settings when no files exist."""
        merged = settings_manager.read_merged_settings()

        assert isinstance(merged, ClaudeSettings)
        assert merged.hooks is None

    def test_write_and_read_user_settings(self, settings_manager, sample_settings):
        """Test writing and reading user settings."""
        backup_path = settings_manager.write_user_settings(sample_settings)

        assert backup_path is None  # No backup for new file

        read_settings = settings_manager.read_user_settings()

        assert read_settings is not None
        assert "PreToolUse" in read_settings.hooks
        assert read_settings.permissions == {"allow": ["test"]}

    def test_write_and_read_project_settings(self, settings_manager, sample_settings):
        """Test writing and reading project settings."""
        backup_path = settings_manager.write_project_settings(sample_settings)

        assert backup_path is None  # No backup for new file

        read_settings = settings_manager.read_project_settings()

        assert read_settings is not None
        assert "PreToolUse" in read_settings.hooks
        assert read_settings.permissions == {"allow": ["test"]}

    def test_backup_creation(self, settings_manager, sample_settings):
        """Test backup file creation."""
        # Write initial settings
        settings_manager.write_user_settings(sample_settings, create_backup=False)

        # Update settings (should create backup)
        updated_settings = sample_settings.model_copy()
        updated_settings.permissions = {"allow": ["updated"]}

        backup_path = settings_manager.write_user_settings(updated_settings)

        assert backup_path is not None
        assert backup_path.exists()
        assert backup_path.name == "settings.json.backup"

        # Verify original content in backup
        with open(backup_path) as f:
            backup_data = json.load(f)
        assert backup_data["permissions"] == {"allow": ["test"]}

    def test_merge_settings(self, settings_manager):
        """Test merging user and project settings."""
        # Create user settings
        user_hook = HookMatcher(matcher="user.*", hooks=[HookCommand(type="command", command="user-command")])
        user_settings = ClaudeSettings(hooks={"PreToolUse": [user_hook]}, permissions={"allow": ["user-perm"]})

        # Create project settings
        project_hook = HookMatcher(matcher="project.*", hooks=[HookCommand(type="command", command="project-command")])
        project_settings = ClaudeSettings(
            hooks={"PostToolUse": [project_hook]},
            permissions={"allow": ["project-perm"]},  # Should override user
            enabledMcpjsonServers=["project-server"],
        )

        settings_manager.write_user_settings(user_settings)
        settings_manager.write_project_settings(project_settings)

        merged = settings_manager.read_merged_settings()

        # Project settings should override user for permissions
        assert merged.permissions == {"allow": ["project-perm"]}
        assert merged.enabledMcpjsonServers == ["project-server"]

        # Hooks should be merged
        assert "PreToolUse" in merged.hooks
        assert "PostToolUse" in merged.hooks

    def test_add_hooks_to_user_settings(self, settings_manager):
        """Test adding hooks to user settings."""
        hook_matcher = HookMatcher(matcher=".*", hooks=[HookCommand(type="command", command="test-command")])
        event_hooks = {"PreToolUse": [hook_matcher]}

        backup_path = settings_manager.add_hooks_to_user_settings(event_hooks)

        assert backup_path is None  # No backup for new file

        read_settings = settings_manager.read_user_settings()
        assert "PreToolUse" in read_settings.hooks
        assert read_settings.hooks["PreToolUse"][0].matcher == ".*"

    def test_add_hooks_merge_mode(self, settings_manager):
        """Test adding hooks in merge mode."""
        # Add initial hooks
        initial_hook = HookMatcher(matcher="initial.*", hooks=[HookCommand(type="command", command="initial-command")])
        settings_manager.add_hooks_to_user_settings({"PreToolUse": [initial_hook]})

        # Add additional hooks
        additional_hook = HookMatcher(
            matcher="additional.*", hooks=[HookCommand(type="command", command="additional-command")]
        )
        settings_manager.add_hooks_to_user_settings({"PreToolUse": [additional_hook]}, merge=True)

        read_settings = settings_manager.read_user_settings()
        pre_tool_use_hooks = read_settings.hooks["PreToolUse"]

        assert len(pre_tool_use_hooks) == 2
        matchers = {hook.matcher for hook in pre_tool_use_hooks}
        assert "initial.*" in matchers
        assert "additional.*" in matchers

    def test_remove_claude_hooks(self, settings_manager):
        """Test removing Claude Hooks Framework hooks."""
        # Add mixed hooks
        claude_hook = HookMatcher(
            matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
        )
        other_hook = HookMatcher(matcher=".*", hooks=[HookCommand(type="command", command="other-tool capture")])

        mixed_settings = ClaudeSettings(hooks={"PreToolUse": [claude_hook, other_hook], "PostToolUse": [claude_hook]})
        settings_manager.write_user_settings(mixed_settings)

        # Remove Claude Hooks
        backup_path = settings_manager.remove_claude_hooks("user")

        assert backup_path is not None
        assert backup_path.exists()

        # Verify removal
        read_settings = settings_manager.read_user_settings()

        # PreToolUse should only have other hook
        assert len(read_settings.hooks["PreToolUse"]) == 1
        assert "other-tool" in read_settings.hooks["PreToolUse"][0].hooks[0].command

        # PostToolUse should be removed entirely
        assert "PostToolUse" not in read_settings.hooks

    def test_remove_claude_hooks_none_found(self, settings_manager):
        """Test removing Claude Hooks when none exist."""
        # Create settings without claude-hooks commands
        other_hook = HookMatcher(matcher=".*", hooks=[HookCommand(type="command", command="other-tool capture")])
        non_claude_settings = ClaudeSettings(hooks={"PreToolUse": [other_hook]})
        settings_manager.write_user_settings(non_claude_settings)

        # Attempt to remove (should not create backup)
        backup_path = settings_manager.remove_claude_hooks("user")

        assert backup_path is None

    def test_validate_settings(self, settings_manager, sample_settings):
        """Test settings validation."""
        settings_manager.write_user_settings(sample_settings)

        validation_result = settings_manager.validate_settings()

        assert validation_result["valid"] is True
        assert validation_result["hooks_count"] == 1
        assert "PreToolUse" in validation_result["events_configured"]
        assert len(validation_result["errors"]) == 0

    def test_validate_settings_with_errors(self, settings_manager):
        """Test settings validation with errors."""
        # Create settings with invalid regex
        invalid_hook = HookMatcher(
            matcher="[unclosed",  # Invalid regex
            hooks=[HookCommand(type="command", command="test")],
        )
        invalid_settings = ClaudeSettings(hooks={"PreToolUse": [invalid_hook]})

        settings_manager.write_user_settings(invalid_settings)

        validation_result = settings_manager.validate_settings()

        assert validation_result["valid"] is False
        assert len(validation_result["errors"]) > 0
        assert any("regex" in error.lower() for error in validation_result["errors"])

    def test_list_installed_hooks(self, settings_manager):
        """Test listing installed hooks."""
        # Add user hooks
        user_hook = HookMatcher(
            matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
        )
        settings_manager.add_hooks_to_user_settings({"PreToolUse": [user_hook]})

        # Add project hooks
        project_hook = HookMatcher(matcher=".*", hooks=[HookCommand(type="command", command="other-command")])
        settings_manager.add_hooks_to_project_settings({"PostToolUse": [project_hook]})

        hooks_info = settings_manager.list_installed_hooks()

        assert hooks_info["total_hooks"] == 2
        assert hooks_info["claude_hooks_count"] == 1
        assert "PreToolUse" in hooks_info["user_hooks"]
        assert "PostToolUse" in hooks_info["project_hooks"]

        # Check hook details
        user_pre_tool_hook = hooks_info["user_hooks"]["PreToolUse"][0]
        assert user_pre_tool_hook["is_claude_hooks"] is True
        assert user_pre_tool_hook["matcher"] == ".*"

        project_post_tool_hook = hooks_info["project_hooks"]["PostToolUse"][0]
        assert project_post_tool_hook["is_claude_hooks"] is False

    def test_cleanup_backup_files(self, settings_manager, sample_settings):
        """Test backup file cleanup."""
        import time

        # Create a backup file
        settings_manager.write_user_settings(sample_settings)
        settings_manager.write_user_settings(sample_settings)  # Creates backup

        # Create an old backup file
        old_backup = settings_manager.user_settings_path.with_suffix(".json.backup")
        if not old_backup.exists():
            old_backup.touch()

        # Set modification time to old
        old_time = time.time() - (8 * 24 * 60 * 60)  # 8 days ago
        os.utime(old_backup, (old_time, old_time))

        # Cleanup with 7-day threshold
        removed_count = settings_manager.cleanup_backup_files(max_age_days=7)

        assert removed_count >= 1

    def test_invalid_json_file(self, settings_manager):
        """Test handling of invalid JSON files."""
        # Create directory first
        settings_manager.user_settings_path.parent.mkdir(parents=True, exist_ok=True)

        # Write invalid JSON
        with open(settings_manager.user_settings_path, "w") as f:
            f.write('{"invalid": json}')

        with pytest.raises(ValueError, match="Invalid JSON"):
            settings_manager.read_user_settings()

    def test_file_not_found_validation(self, settings_manager):
        """Test validation of non-existent files."""
        nonexistent_file = Path("/nonexistent/path/settings.json")

        validation_result = settings_manager.validate_settings(nonexistent_file)

        assert validation_result["valid"] is False
        assert "not found" in validation_result["errors"][0].lower()

    @pytest.mark.parametrize(
        "scope,invalid",
        [
            ("invalid_scope", True),
            ("user", False),
            ("project", False),
        ],
    )
    def test_remove_hooks_scope_validation(self, settings_manager, scope, invalid):
        """Test scope validation in remove_claude_hooks."""
        if invalid:
            with pytest.raises(ValueError, match="Invalid scope"):
                settings_manager.remove_claude_hooks(scope)
        else:
            # Should not raise error
            result = settings_manager.remove_claude_hooks(scope)
            assert result is None  # No hooks to remove
