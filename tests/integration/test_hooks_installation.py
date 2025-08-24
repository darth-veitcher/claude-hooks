"""Integration tests for hooks installation system."""

import json
import tempfile
from pathlib import Path

import pytest

from claude_hooks.core.hooks_templates import HookTemplates
from claude_hooks.core.settings import ClaudeSettingsManager


@pytest.fixture
def temp_project_dir():
    """Create temporary project directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        project_dir = Path(temp_dir) / "project"
        project_dir.mkdir()

        # Create .claude directories
        user_claude_dir = Path(temp_dir) / "user" / ".claude"
        project_claude_dir = project_dir / ".claude"

        user_claude_dir.mkdir(parents=True)
        project_claude_dir.mkdir(parents=True)

        yield {"project_dir": project_dir, "user_claude_dir": user_claude_dir, "project_claude_dir": project_claude_dir}


class TestHooksInstallationIntegration:
    """Integration tests for the complete hooks installation system."""

    def test_complete_installation_workflow(self, temp_project_dir):
        """Test complete installation workflow from templates to settings."""
        # Initialize components
        settings_manager = ClaudeSettingsManager(temp_project_dir["project_dir"])
        settings_manager.user_settings_path = temp_project_dir["user_claude_dir"] / "settings.json"
        settings_manager.project_settings_path = temp_project_dir["project_claude_dir"] / "settings.json"

        hook_templates = HookTemplates("sqlite+aiosqlite:///test.db")

        # Generate essential hooks
        hooks_config = hook_templates.get_essential_hooks()

        # Validate configuration
        validation = hook_templates.validate_hook_configuration(hooks_config)
        assert validation["valid"] if "valid" in validation else len(validation["errors"]) == 0

        # Install to user settings
        backup_path = settings_manager.add_hooks_to_user_settings(hooks_config)
        assert backup_path is None  # No backup for new file

        # Verify installation
        user_settings = settings_manager.read_user_settings()
        assert user_settings is not None
        assert user_settings.hooks is not None
        assert "PreToolUse" in user_settings.hooks
        assert "PostToolUse" in user_settings.hooks
        assert "SessionStart" in user_settings.hooks
        assert "Stop" in user_settings.hooks

        # Verify hook structure
        pre_tool_hook = user_settings.hooks["PreToolUse"][0]
        assert pre_tool_hook.matcher == ".*"
        assert len(pre_tool_hook.hooks) == 1
        assert "claude-hooks capture pre-tool-use" in pre_tool_hook.hooks[0].command
        assert "sqlite+aiosqlite:///test.db" in pre_tool_hook.hooks[0].command

        # Test validation
        validation_result = settings_manager.validate_settings()
        assert validation_result["valid"] is True
        assert validation_result["hooks_count"] == 4  # 4 essential events

        # Test listing hooks
        hooks_info = settings_manager.list_installed_hooks()
        assert hooks_info["total_hooks"] == 4
        assert hooks_info["claude_hooks_count"] == 4
        assert len(hooks_info["user_hooks"]) == 4
        assert len(hooks_info["project_hooks"]) == 0

        # Install to project settings (different hooks)
        project_hooks = hook_templates.get_performance_optimized_hooks()
        settings_manager.add_hooks_to_project_settings(project_hooks)

        # Test merged settings
        merged_settings = settings_manager.read_merged_settings()
        assert merged_settings.hooks is not None

        # Project hooks should take precedence for same event types
        project_pre_tool = merged_settings.hooks["PreToolUse"]
        assert len(project_pre_tool) >= 1

        # Test updated hooks listing
        updated_hooks_info = settings_manager.list_installed_hooks()
        assert updated_hooks_info["total_hooks"] > 4  # More hooks now
        assert len(updated_hooks_info["project_hooks"]) > 0

    def test_hook_removal_workflow(self, temp_project_dir):
        """Test complete hook removal workflow."""
        settings_manager = ClaudeSettingsManager(temp_project_dir["project_dir"])
        settings_manager.user_settings_path = temp_project_dir["user_claude_dir"] / "settings.json"

        hook_templates = HookTemplates()

        # Install hooks first
        hooks_config = hook_templates.get_essential_hooks()
        settings_manager.add_hooks_to_user_settings(hooks_config)

        # Add some non-Claude hooks
        from claude_hooks.core.settings import HookCommand, HookMatcher

        other_hook = HookMatcher(matcher=".*", hooks=[HookCommand(type="command", command="other-tool capture")])

        # Read existing and merge
        existing = settings_manager.read_user_settings()
        existing.hooks["PreToolUse"].append(other_hook)
        existing.hooks["CustomEvent"] = [other_hook]
        settings_manager.write_user_settings(existing)

        # Verify mixed installation
        pre_removal = settings_manager.list_installed_hooks()
        assert pre_removal["claude_hooks_count"] == 4  # Still 4 Claude hooks
        assert pre_removal["total_hooks"] > 4  # But more total hooks

        # Remove Claude hooks
        backup_path = settings_manager.remove_claude_hooks("user")
        assert backup_path is not None
        assert backup_path.exists()

        # Verify removal
        post_removal = settings_manager.list_installed_hooks()
        assert post_removal["claude_hooks_count"] == 0
        assert post_removal["total_hooks"] == 2  # Only other hooks remain

        # Verify specific hooks remain
        remaining_settings = settings_manager.read_user_settings()
        assert "CustomEvent" in remaining_settings.hooks
        pre_tool_hooks = remaining_settings.hooks.get("PreToolUse", [])
        if pre_tool_hooks:  # May be empty if all hooks were Claude hooks
            for hook in pre_tool_hooks:
                for command in hook.hooks:
                    assert "claude-hooks" not in command.command

    def test_template_validation_integration(self, temp_project_dir):  # noqa: ARG002
        """Test template validation with real hook configurations."""
        hook_templates = HookTemplates("postgresql://test:pass@localhost/db")

        # Test all template types
        template_types = [
            ("essential", hook_templates.get_essential_hooks()),
            ("all", hook_templates.get_all_standard_hooks()),
            ("performance", hook_templates.get_performance_optimized_hooks()),
        ]

        for template_name, hooks_config in template_types:
            validation = hook_templates.validate_hook_configuration(hooks_config)

            # Should not have errors
            assert len(validation["errors"]) == 0, f"{template_name} template has errors: {validation['errors']}"

            # Should find Claude hooks commands
            claude_hooks_info = [msg for msg in validation["info"] if "Claude Hooks command found" in msg]
            assert len(claude_hooks_info) > 0, f"{template_name} template should contain Claude Hooks commands"

            # Check database URL is used
            for _event_type, matchers in hooks_config.items():
                for matcher in matchers:
                    for hook in matcher.hooks:
                        if "claude-hooks" in hook.command:
                            assert "postgresql://test:pass@localhost/db" in hook.command

    def test_settings_file_structure(self, temp_project_dir):
        """Test that generated settings files have correct JSON structure."""
        settings_manager = ClaudeSettingsManager(temp_project_dir["project_dir"])
        settings_manager.user_settings_path = temp_project_dir["user_claude_dir"] / "settings.json"

        hook_templates = HookTemplates()
        hooks_config = hook_templates.get_essential_hooks()

        settings_manager.add_hooks_to_user_settings(hooks_config)

        # Read raw JSON to verify structure
        with open(settings_manager.user_settings_path) as f:
            raw_json = json.load(f)

        # Verify top-level structure
        assert "hooks" in raw_json

        # Verify hooks structure
        hooks = raw_json["hooks"]
        assert isinstance(hooks, dict)

        for _event_type, matchers in hooks.items():
            assert isinstance(matchers, list)
            assert len(matchers) > 0

            for matcher in matchers:
                assert "matcher" in matcher
                assert "hooks" in matcher
                assert isinstance(matcher["hooks"], list)

                for hook in matcher["hooks"]:
                    assert "type" in hook
                    assert "command" in hook
                    assert hook["type"] == "command"
                    assert isinstance(hook["command"], str)

                    # Verify optional fields
                    if "timeout" in hook:
                        assert isinstance(hook["timeout"], int)
                        assert hook["timeout"] > 0

                    if "env" in hook:
                        assert isinstance(hook["env"], dict)

        # Verify JSON is well-formed by reading it back through settings manager
        reloaded_settings = settings_manager.read_user_settings()
        assert reloaded_settings is not None
        assert len(reloaded_settings.hooks) == len(hooks_config)

    def test_environment_variable_substitution(self, temp_project_dir):  # noqa: ARG002
        """Test that environment variables work correctly in generated hooks."""
        import os
        from unittest.mock import patch

        # Test with environment variable
        test_db_url = "sqlite+aiosqlite:///custom_from_env.db"

        with patch.dict(os.environ, {"CLAUDE_HOOKS_DATABASE_URL": test_db_url}):
            hook_templates = HookTemplates()  # Should pick up env var

            assert hook_templates.database_url == test_db_url

            hooks_config = hook_templates.get_essential_hooks()

            # Verify environment variable is used in commands
            for _event_type, matchers in hooks_config.items():
                for matcher in matchers:
                    for hook in matcher.hooks:
                        if "claude-hooks" in hook.command:
                            assert test_db_url in hook.command
                            assert hook.env["CLAUDE_HOOKS_DATABASE_URL"] == test_db_url

    def test_backup_and_restore_workflow(self, temp_project_dir):
        """Test backup creation and restoration workflow."""
        settings_manager = ClaudeSettingsManager(temp_project_dir["project_dir"])
        settings_manager.user_settings_path = temp_project_dir["user_claude_dir"] / "settings.json"

        hook_templates = HookTemplates()

        # Install initial hooks
        initial_hooks = hook_templates.get_essential_hooks()
        settings_manager.add_hooks_to_user_settings(initial_hooks)

        original_content = settings_manager.read_user_settings()

        # Install different hooks (should create backup)
        performance_hooks = hook_templates.get_performance_optimized_hooks()
        backup_path = settings_manager.add_hooks_to_user_settings(performance_hooks, merge=False)

        assert backup_path is not None
        assert backup_path.exists()

        # Verify backup contains original content
        with open(backup_path) as f:
            backup_data = json.load(f)

        # The backup should have the original hooks structure
        assert "hooks" in backup_data
        assert set(backup_data["hooks"].keys()) == set(original_content.hooks.keys())

        # Current settings should have new hooks
        current_settings = settings_manager.read_user_settings()
        current_hooks = current_settings.hooks

        # Should have performance-optimized structure (specific matchers, shorter timeouts)
        pre_tool_hook = current_hooks["PreToolUse"][0].hooks[0]
        assert pre_tool_hook.timeout == 2  # Performance optimized timeout

        # Restore from backup
        settings_manager._restore_backup(settings_manager.user_settings_path, backup_path)

        # Verify restoration
        restored_settings = settings_manager.read_user_settings()
        assert set(restored_settings.hooks.keys()) == set(original_content.hooks.keys())

        # Should have original timeout (3s for essential hooks)
        restored_pre_tool_hook = restored_settings.hooks["PreToolUse"][0].hooks[0]
        assert restored_pre_tool_hook.timeout == 3
