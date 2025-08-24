"""Tests for hooks management CLI commands in setup.py."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from claude_hooks.cli.setup import app
from claude_hooks.core.settings import ClaudeSettings, HookCommand, HookMatcher


@pytest.fixture
def runner():
    """Create CLI test runner."""
    return CliRunner()


@pytest.fixture
def temp_dir():
    """Create temporary directory for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def mock_settings_manager(temp_dir):
    """Create a mock settings manager."""
    with patch("claude_hooks.cli.setup.ClaudeSettingsManager") as mock_class:
        mock_manager = MagicMock()
        mock_manager.user_settings_path = temp_dir / "user" / ".claude" / "settings.json"
        mock_manager.project_settings_path = temp_dir / "project" / ".claude" / "settings.json"

        # Default empty hooks
        mock_manager.list_installed_hooks.return_value = {
            "total_hooks": 0,
            "claude_hooks_count": 0,
            "user_hooks": {},
            "project_hooks": {},
        }

        # Default valid validation
        mock_manager.validate_settings.return_value = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "hooks_count": 4,
        }

        mock_class.return_value = mock_manager
        yield mock_manager


@pytest.fixture
def mock_hook_templates():
    """Create mock hook templates."""
    with patch("claude_hooks.cli.setup.HookTemplates") as mock_class:
        mock_templates = MagicMock()
        mock_templates.database_url = "sqlite+aiosqlite:///test.db"

        # Sample hooks configuration
        sample_hooks = {
            "PreToolUse": [
                HookMatcher(
                    matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                )
            ],
            "PostToolUse": [
                HookMatcher(
                    matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture post-tool-use")]
                )
            ],
        }

        mock_templates.get_essential_hooks.return_value = sample_hooks
        mock_templates.get_all_standard_hooks.return_value = sample_hooks
        mock_templates.get_performance_optimized_hooks.return_value = sample_hooks

        # Default validation passes
        mock_templates.validate_hook_configuration.return_value = {
            "errors": [],
            "warnings": [],
            "info": ["Claude Hooks commands found"],
        }

        mock_class.return_value = mock_templates
        yield mock_templates


class TestInstallHooksCommand:
    """Test the install-hooks command."""

    def test_install_hooks_basic_batch_mode(self, runner, mock_settings_manager, mock_hook_templates):
        """Test basic installation in batch mode."""
        result = runner.invoke(app, ["install-hooks", "--batch"])

        assert result.exit_code == 0
        assert "Installing Claude Hooks Framework Hooks" in result.stdout
        assert "Hooks installed successfully!" in result.stdout

        # Verify methods were called
        mock_settings_manager.add_hooks_to_user_settings.assert_called_once()
        mock_hook_templates.get_essential_hooks.assert_called_once()

    def test_install_hooks_project_scope(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation to project scope."""
        result = runner.invoke(app, ["install-hooks", "--scope", "project", "--batch"])

        assert result.exit_code == 0
        mock_settings_manager.add_hooks_to_project_settings.assert_called_once()

    def test_install_hooks_all_template(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with all template."""
        result = runner.invoke(app, ["install-hooks", "--template", "all", "--batch"])

        assert result.exit_code == 0
        mock_hook_templates.get_all_standard_hooks.assert_called_once()

    def test_install_hooks_performance_template(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with performance template."""
        result = runner.invoke(app, ["install-hooks", "--template", "performance", "--batch"])

        assert result.exit_code == 0
        mock_hook_templates.get_performance_optimized_hooks.assert_called_once()

    def test_install_hooks_specific_events(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with specific events."""
        result = runner.invoke(app, ["install-hooks", "--events", "PreToolUse", "--events", "PostToolUse", "--batch"])

        assert result.exit_code == 0
        mock_hook_templates.get_all_standard_hooks.assert_called_with(".*", ["PreToolUse", "PostToolUse"])

    def test_install_hooks_custom_matcher(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with custom matcher."""
        result = runner.invoke(app, ["install-hooks", "--matcher", "Bash.*", "--batch"])

        assert result.exit_code == 0
        mock_hook_templates.get_essential_hooks.assert_called_with("Bash.*")

    def test_install_hooks_custom_database(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with custom database URL."""
        with patch("claude_hooks.cli.setup.HookTemplates") as mock_templates_class:
            mock_templates = MagicMock()
            mock_templates.database_url = "postgresql://test/db"
            mock_templates.get_essential_hooks.return_value = {}
            mock_templates.validate_hook_configuration.return_value = {"errors": [], "warnings": []}
            mock_templates_class.return_value = mock_templates

            result = runner.invoke(app, ["install-hooks", "--db", "postgresql://test/db", "--batch"])

            assert result.exit_code == 0
            mock_templates_class.assert_called_with("postgresql://test/db")

    def test_install_hooks_existing_hooks_without_force(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with existing hooks without force flag."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 2,
            "claude_hooks_count": 2,
            "user_hooks": {},
            "project_hooks": {},
        }

        result = runner.invoke(app, ["install-hooks", "--batch"])

        assert result.exit_code == 1
        assert "existing Claude Hooks" in result.stdout
        assert "Use --force" in result.stdout

    def test_install_hooks_existing_hooks_with_force(self, runner, mock_settings_manager, mock_hook_templates):
        """Test installation with existing hooks using force flag."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 2,
            "claude_hooks_count": 2,
            "user_hooks": {},
            "project_hooks": {},
        }

        result = runner.invoke(app, ["install-hooks", "--force", "--batch"])

        assert result.exit_code == 0
        # Verify force was passed to add_hooks method
        mock_settings_manager.add_hooks_to_user_settings.assert_called_with(
            mock_hook_templates.get_essential_hooks.return_value,
            merge=False,  # Not merge because force=True
        )

    def test_install_hooks_validation_errors(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with validation errors."""
        mock_hook_templates.validate_hook_configuration.return_value = {
            "errors": ["Invalid regex pattern"],
            "warnings": [],
        }

        result = runner.invoke(app, ["install-hooks", "--batch"])

        assert result.exit_code == 1
        assert "validation failed" in result.stdout
        assert "Invalid regex pattern" in result.stdout

    def test_install_hooks_validation_warnings_batch(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with validation warnings in batch mode."""
        mock_hook_templates.validate_hook_configuration.return_value = {
            "errors": [],
            "warnings": ["Performance warning"],
        }

        result = runner.invoke(app, ["install-hooks", "--batch"])

        # Should succeed in batch mode despite warnings
        assert result.exit_code == 0

    def test_install_hooks_invalid_template_type(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test installation with invalid template type."""
        result = runner.invoke(app, ["install-hooks", "--template", "invalid", "--batch"])

        assert result.exit_code == 1
        assert "Unknown template type" in result.stdout

    def test_install_hooks_backup_created(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test that backup is created during installation."""
        backup_path = Path("/test/backup.json")
        mock_settings_manager.add_hooks_to_user_settings.return_value = backup_path

        result = runner.invoke(app, ["install-hooks", "--batch"])

        assert result.exit_code == 0
        assert "Backup created" in result.stdout
        assert str(backup_path) in result.stdout

    @patch("claude_hooks.cli.setup.Confirm.ask")
    @patch("claude_hooks.cli.setup.Prompt.ask")
    def test_install_hooks_interactive_mode(
        self,
        mock_prompt,
        mock_confirm,
        runner,
        mock_settings_manager,  # noqa: ARG002
        mock_hook_templates,  # noqa: ARG002
    ):
        """Test interactive installation mode."""
        # Mock interactive responses
        mock_confirm.side_effect = [True, True, True]  # Confirm scope, db, matcher
        mock_prompt.return_value = "essential"

        result = runner.invoke(app, ["install-hooks", "--interactive"])

        assert result.exit_code == 0
        assert "Hook Installation Configuration" in result.stdout

        # Verify interactive prompts were called
        assert mock_confirm.call_count >= 1

    def test_install_hooks_exception_handling(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test exception handling in install hooks."""
        mock_settings_manager.add_hooks_to_user_settings.side_effect = Exception("Test error")

        result = runner.invoke(app, ["install-hooks", "--batch"])

        assert result.exit_code == 1
        assert "Hook installation failed" in result.stdout
        assert "Test error" in result.stdout


class TestUninstallHooksCommand:
    """Test the uninstall-hooks command."""

    def test_uninstall_hooks_no_hooks_found(self, runner, mock_settings_manager):  # noqa: ARG002
        """Test uninstalling when no hooks exist."""
        result = runner.invoke(app, ["uninstall-hooks", "--batch"])

        assert result.exit_code == 0
        assert "No Claude Hooks Framework hooks found" in result.stdout

    def test_uninstall_hooks_user_scope(self, runner, mock_settings_manager):
        """Test uninstalling from user scope."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "claude_hooks_count": 2,
            "user_hooks": {"PreToolUse": [{"is_claude_hooks": True}]},
            "project_hooks": {},
        }
        mock_settings_manager.remove_claude_hooks.return_value = Path("/backup.json")

        result = runner.invoke(app, ["uninstall-hooks", "--scope", "user", "--batch"])

        assert result.exit_code == 0
        assert "Hooks uninstalled successfully!" in result.stdout
        mock_settings_manager.remove_claude_hooks.assert_called_once_with("user")

    def test_uninstall_hooks_both_scopes(self, runner, mock_settings_manager):
        """Test uninstalling from both scopes."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "claude_hooks_count": 2,
            "user_hooks": {"PreToolUse": [{"is_claude_hooks": True}]},
            "project_hooks": {"PostToolUse": [{"is_claude_hooks": True}]},
        }
        mock_settings_manager.remove_claude_hooks.return_value = Path("/backup.json")

        result = runner.invoke(app, ["uninstall-hooks", "--scope", "both", "--batch"])

        assert result.exit_code == 0

        # Should call remove_claude_hooks twice
        calls = mock_settings_manager.remove_claude_hooks.call_args_list
        assert len(calls) == 2
        call_scopes = {call[0][0] for call in calls}
        assert call_scopes == {"user", "project"}

    def test_uninstall_hooks_restore_backup(self, runner, mock_settings_manager, temp_dir):
        """Test uninstalling with backup restoration."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "claude_hooks_count": 1,
            "user_hooks": {},
            "project_hooks": {},
        }

        # Create mock backup files
        user_backup = temp_dir / "user_backup.json"
        user_backup.touch()

        mock_settings_manager.user_settings_path.with_suffix.return_value = user_backup

        result = runner.invoke(app, ["uninstall-hooks", "--restore-backup", "--batch"])

        assert result.exit_code == 0
        assert "Restoring from backup" in result.stdout

    def test_uninstall_hooks_no_backup_found(self, runner, mock_settings_manager):
        """Test uninstalling with backup restoration when no backup exists."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "claude_hooks_count": 1,
            "user_hooks": {},
            "project_hooks": {},
        }

        # Mock non-existent backup
        mock_backup = MagicMock()
        mock_backup.exists.return_value = False
        mock_settings_manager.user_settings_path.with_suffix.return_value = mock_backup

        result = runner.invoke(app, ["uninstall-hooks", "--restore-backup", "--batch"])

        assert result.exit_code == 1
        assert "No backup files found" in result.stdout

    @patch("claude_hooks.cli.setup.Confirm.ask")
    def test_uninstall_hooks_interactive_cancelled(self, mock_confirm, runner, mock_settings_manager):
        """Test cancelling uninstall in interactive mode."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "claude_hooks_count": 1,
            "user_hooks": {"PreToolUse": [{"is_claude_hooks": True, "matcher": ".*", "command": "test"}]},
            "project_hooks": {},
        }

        mock_confirm.return_value = False  # User cancels

        result = runner.invoke(app, ["uninstall-hooks", "--interactive"])

        assert result.exit_code == 0
        assert "Uninstallation cancelled" in result.stdout

    def test_uninstall_hooks_exception_handling(self, runner, mock_settings_manager):
        """Test exception handling in uninstall hooks."""
        mock_settings_manager.list_installed_hooks.side_effect = Exception("Test error")

        result = runner.invoke(app, ["uninstall-hooks", "--batch"])

        assert result.exit_code == 1
        assert "Hook uninstallation failed" in result.stdout
        assert "Test error" in result.stdout


class TestValidateHooksCommand:
    """Test the validate-hooks command."""

    def test_validate_hooks_no_hooks(self, runner, mock_settings_manager):
        """Test validating when no hooks exist."""
        mock_settings_manager.read_merged_settings.return_value = ClaudeSettings()

        result = runner.invoke(app, ["validate-hooks"])

        assert result.exit_code == 0
        assert "No hooks found to validate" in result.stdout

    def test_validate_hooks_success(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test successful hook validation."""
        sample_settings = ClaudeSettings(
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                    )
                ]
            }
        )

        mock_settings_manager.read_merged_settings.return_value = sample_settings

        result = runner.invoke(app, ["validate-hooks"])

        assert result.exit_code == 0
        assert "All hooks validated successfully!" in result.stdout
        assert "Validation Results:" in result.stdout

    def test_validate_hooks_with_errors(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test hook validation with errors."""
        sample_settings = ClaudeSettings(
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                    )
                ]
            }
        )

        mock_settings_manager.read_merged_settings.return_value = sample_settings
        mock_settings_manager.validate_settings.return_value = {
            "valid": False,
            "errors": ["Test error"],
            "warnings": [],
            "hooks_count": 1,
            "events_configured": ["PreToolUse"],
        }

        result = runner.invoke(app, ["validate-hooks"])

        assert result.exit_code == 1
        assert "Validation failed" in result.stdout
        assert "Test error" in result.stdout

    def test_validate_hooks_with_warnings(self, runner, mock_settings_manager, mock_hook_templates):  # noqa: ARG002
        """Test hook validation with warnings."""
        sample_settings = ClaudeSettings(
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                    )
                ]
            }
        )

        mock_settings_manager.read_merged_settings.return_value = sample_settings
        mock_settings_manager.validate_settings.return_value = {
            "valid": True,
            "errors": [],
            "warnings": ["Test warning"],
            "hooks_count": 1,
            "events_configured": ["PreToolUse"],
        }

        result = runner.invoke(app, ["validate-hooks"])

        assert result.exit_code == 0
        assert "Validation passed with warnings" in result.stdout
        assert "Test warning" in result.stdout

    def test_validate_hooks_user_scope(self, runner, mock_settings_manager):
        """Test validating user scope only."""
        mock_settings_manager.read_user_settings.return_value = ClaudeSettings()

        result = runner.invoke(app, ["validate-hooks", "--scope", "user"])

        assert result.exit_code == 0
        mock_settings_manager.read_user_settings.assert_called_once()

    def test_validate_hooks_project_scope(self, runner, mock_settings_manager):
        """Test validating project scope only."""
        mock_settings_manager.read_project_settings.return_value = ClaudeSettings()

        result = runner.invoke(app, ["validate-hooks", "--scope", "project"])

        assert result.exit_code == 0
        mock_settings_manager.read_project_settings.assert_called_once()

    @patch("claude_hooks.cli.setup.subprocess.run")
    def test_validate_hooks_check_commands_success(self, mock_subprocess, runner, mock_settings_manager):
        """Test command executability check success."""
        sample_settings = ClaudeSettings(
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                    )
                ]
            }
        )

        mock_settings_manager.read_merged_settings.return_value = sample_settings
        mock_subprocess.return_value.returncode = 0

        result = runner.invoke(app, ["validate-hooks", "--check-commands"])

        assert result.exit_code == 0
        assert "claude-hooks command is executable" in result.stdout
        mock_subprocess.assert_called_once()

    @patch("claude_hooks.cli.setup.subprocess.run")
    def test_validate_hooks_check_commands_failure(self, mock_subprocess, runner, mock_settings_manager):
        """Test command executability check failure."""
        sample_settings = ClaudeSettings(
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher=".*", hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use")]
                    )
                ]
            }
        )

        mock_settings_manager.read_merged_settings.return_value = sample_settings
        mock_subprocess.side_effect = FileNotFoundError()

        result = runner.invoke(app, ["validate-hooks", "--check-commands"])

        assert result.exit_code == 1
        assert "claude-hooks command not found" in result.stdout

    def test_validate_hooks_fix_issues(self, runner, mock_settings_manager):
        """Test automatic issue fixing."""
        # Create settings with old database URL format
        hook_with_old_url = HookMatcher(
            matcher=".*",
            hooks=[HookCommand(type="command", command="claude-hooks capture pre-tool-use --db sqlite:///old.db")],
        )
        sample_settings = ClaudeSettings(hooks={"PreToolUse": [hook_with_old_url]})

        mock_settings_manager.read_merged_settings.return_value = sample_settings
        mock_settings_manager.validate_settings.return_value = {
            "valid": False,
            "errors": ["Old database URL format"],
            "warnings": [],
            "hooks_count": 1,
            "events_configured": ["PreToolUse"],
        }

        result = runner.invoke(app, ["validate-hooks", "--fix", "--scope", "user"])

        assert result.exit_code == 0
        assert "Attempting to fix issues" in result.stdout

        # Should attempt to write back fixed settings
        mock_settings_manager.write_user_settings.assert_called_once()

    def test_validate_hooks_exception_handling(self, runner, mock_settings_manager):
        """Test exception handling in validate hooks."""
        mock_settings_manager.read_merged_settings.side_effect = Exception("Test error")

        result = runner.invoke(app, ["validate-hooks"])

        assert result.exit_code == 1
        assert "Hook validation failed" in result.stdout
        assert "Test error" in result.stdout


class TestListHooksCommand:
    """Test the list-hooks command."""

    def test_list_hooks_no_hooks(self, runner, mock_settings_manager):  # noqa: ARG002
        """Test listing when no hooks exist."""
        result = runner.invoke(app, ["list-hooks"])

        assert result.exit_code == 0
        assert "No hooks installed" in result.stdout
        assert "Run 'claude-hooks setup install-hooks'" in result.stdout

    def test_list_hooks_with_hooks(self, runner, mock_settings_manager):
        """Test listing with hooks installed."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 3,
            "claude_hooks_count": 2,
            "user_hooks": {
                "PreToolUse": [
                    {
                        "matcher": ".*",
                        "command": "claude-hooks capture pre-tool-use",
                        "type": "command",
                        "is_claude_hooks": True,
                    }
                ]
            },
            "project_hooks": {
                "PostToolUse": [
                    {"matcher": "Bash.*", "command": "other-tool capture", "type": "command", "is_claude_hooks": False}
                ]
            },
        }

        result = runner.invoke(app, ["list-hooks"])

        assert result.exit_code == 0
        assert "Total hooks: 3" in result.stdout
        assert "Claude Hooks Framework: 2" in result.stdout
        assert "User Hooks" in result.stdout
        assert "Project Hooks" in result.stdout

    def test_list_hooks_user_scope_only(self, runner, mock_settings_manager):
        """Test listing user hooks only."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 1,
            "claude_hooks_count": 1,
            "user_hooks": {
                "PreToolUse": [
                    {
                        "matcher": ".*",
                        "command": "claude-hooks capture pre-tool-use",
                        "type": "command",
                        "is_claude_hooks": True,
                    }
                ]
            },
            "project_hooks": {},
        }

        result = runner.invoke(app, ["list-hooks", "--scope", "user"])

        assert result.exit_code == 0
        assert "User Hooks" in result.stdout
        assert "Project Hooks" not in result.stdout

    def test_list_hooks_claude_hooks_only(self, runner, mock_settings_manager):
        """Test listing Claude Hooks Framework hooks only."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 2,
            "claude_hooks_count": 1,
            "user_hooks": {
                "PreToolUse": [
                    {
                        "matcher": ".*",
                        "command": "claude-hooks capture pre-tool-use",
                        "type": "command",
                        "is_claude_hooks": True,
                    },
                    {"matcher": ".*", "command": "other-tool capture", "type": "command", "is_claude_hooks": False},
                ]
            },
            "project_hooks": {},
        }

        result = runner.invoke(app, ["list-hooks", "--claude-hooks-only"])

        assert result.exit_code == 0
        assert "claude-hooks capture" in result.stdout
        # Should not show the other-tool command when filtering

    def test_list_hooks_json_format(self, runner, mock_settings_manager):
        """Test listing hooks in JSON format."""
        hooks_data = {"total_hooks": 1, "claude_hooks_count": 1, "user_hooks": {}, "project_hooks": {}}
        mock_settings_manager.list_installed_hooks.return_value = hooks_data

        result = runner.invoke(app, ["list-hooks", "--format", "json"])

        assert result.exit_code == 0

        # Output should be valid JSON
        output_data = json.loads(result.stdout)
        assert output_data == hooks_data

    def test_list_hooks_text_format(self, runner, mock_settings_manager):
        """Test listing hooks in text format."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 1,
            "claude_hooks_count": 1,
            "user_hooks": {
                "PreToolUse": [
                    {
                        "matcher": ".*",
                        "command": "claude-hooks capture pre-tool-use",
                        "type": "command",
                        "is_claude_hooks": True,
                    }
                ]
            },
            "project_hooks": {},
        }

        result = runner.invoke(app, ["list-hooks", "--format", "text"])

        assert result.exit_code == 0
        assert "PreToolUse:" in result.stdout
        assert ".*" in result.stdout
        assert "claude-hooks capture" in result.stdout

    def test_list_hooks_recommendations_few_hooks(self, runner, mock_settings_manager):
        """Test recommendations when few hooks are installed."""
        mock_settings_manager.list_installed_hooks.return_value = {
            "total_hooks": 2,
            "claude_hooks_count": 2,
            "user_hooks": {},
            "project_hooks": {},
        }

        result = runner.invoke(app, ["list-hooks"])

        assert result.exit_code == 0
        assert "Consider installing more events" in result.stdout
        assert "--template all" in result.stdout

    def test_list_hooks_exception_handling(self, runner, mock_settings_manager):
        """Test exception handling in list hooks."""
        mock_settings_manager.list_installed_hooks.side_effect = Exception("Test error")

        result = runner.invoke(app, ["list-hooks"])

        assert result.exit_code == 1
        assert "Failed to list hooks" in result.stdout
        assert "Test error" in result.stdout
