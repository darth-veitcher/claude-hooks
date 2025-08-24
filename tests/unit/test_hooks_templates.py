"""Tests for Claude Code hook templates."""

import os
from unittest.mock import patch

import pytest

from claude_hooks.core.hooks_templates import HookTemplates
from claude_hooks.core.settings import HookCommand, HookMatcher


class TestHookTemplates:
    """Test the HookTemplates class."""

    @pytest.fixture
    def hook_templates(self):
        """Create hook templates instance."""
        return HookTemplates()

    @pytest.fixture
    def custom_db_templates(self):
        """Create hook templates with custom database URL."""
        return HookTemplates(database_url="postgresql://user:pass@localhost/hooks")

    def test_initialization_default(self, hook_templates):
        """Test default initialization."""
        assert "sqlite+aiosqlite:///" in hook_templates.database_url
        assert "claude-hooks" in hook_templates.database_url

    def test_initialization_custom_url(self, custom_db_templates):
        """Test initialization with custom database URL."""
        assert custom_db_templates.database_url == "postgresql://user:pass@localhost/hooks"

    def test_initialization_environment_variable(self):
        """Test initialization with environment variable."""
        test_url = "sqlite+aiosqlite:///env_test.db"

        with patch.dict(os.environ, {"CLAUDE_HOOKS_DATABASE_URL": test_url}):
            templates = HookTemplates()
            assert templates.database_url == test_url

    def test_create_capture_command(self, hook_templates):
        """Test creating a capture command."""
        command = hook_templates._create_capture_command("pre-tool-use", timeout=10)

        assert isinstance(command, HookCommand)
        assert command.type == "command"
        assert "claude-hooks capture pre-tool-use" in command.command
        assert command.timeout == 10
        assert "CLAUDE_HOOKS_DATABASE_URL" in command.env
        assert command.env["PYTHONUNBUFFERED"] == "1"

    def test_get_pre_tool_use_hooks(self, hook_templates):
        """Test getting PreToolUse hooks."""
        hooks = hook_templates.get_pre_tool_use_hooks()

        assert len(hooks) == 1
        assert isinstance(hooks[0], HookMatcher)
        assert hooks[0].matcher == ".*"
        assert len(hooks[0].hooks) == 1
        assert "pre-tool-use" in hooks[0].hooks[0].command

    def test_get_pre_tool_use_hooks_custom_matcher(self, hook_templates):
        """Test getting PreToolUse hooks with custom matcher."""
        hooks = hook_templates.get_pre_tool_use_hooks("Bash.*")

        assert hooks[0].matcher == "Bash.*"
        assert "pre-tool-use" in hooks[0].hooks[0].command

    def test_get_post_tool_use_hooks(self, hook_templates):
        """Test getting PostToolUse hooks."""
        hooks = hook_templates.get_post_tool_use_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "post-tool-use" in hooks[0].hooks[0].command

    def test_get_user_prompt_submit_hooks(self, hook_templates):
        """Test getting UserPromptSubmit hooks."""
        hooks = hook_templates.get_user_prompt_submit_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "user-prompt-submit" in hooks[0].hooks[0].command

    def test_get_session_start_hooks(self, hook_templates):
        """Test getting SessionStart hooks."""
        hooks = hook_templates.get_session_start_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "session-start" in hooks[0].hooks[0].command

    def test_get_stop_hooks(self, hook_templates):
        """Test getting Stop hooks."""
        hooks = hook_templates.get_stop_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "stop" in hooks[0].hooks[0].command

    def test_get_notification_hooks(self, hook_templates):
        """Test getting Notification hooks."""
        hooks = hook_templates.get_notification_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "notification" in hooks[0].hooks[0].command

    def test_get_pre_compact_hooks(self, hook_templates):
        """Test getting PreCompact hooks."""
        hooks = hook_templates.get_pre_compact_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "pre-compact" in hooks[0].hooks[0].command

    def test_get_subagent_stop_hooks(self, hook_templates):
        """Test getting SubagentStop hooks."""
        hooks = hook_templates.get_subagent_stop_hooks()

        assert len(hooks) == 1
        assert hooks[0].matcher == ".*"
        assert "subagent-stop" in hooks[0].hooks[0].command

    def test_get_all_standard_hooks(self, hook_templates):
        """Test getting all standard hooks."""
        all_hooks = hook_templates.get_all_standard_hooks()

        expected_events = [
            "PreToolUse",
            "PostToolUse",
            "UserPromptSubmit",
            "SessionStart",
            "Stop",
            "Notification",
            "PreCompact",
            "SubagentStop",
        ]

        assert len(all_hooks) == len(expected_events)
        for event in expected_events:
            assert event in all_hooks
            assert len(all_hooks[event]) == 1
            assert all_hooks[event][0].matcher == ".*"

    def test_get_all_standard_hooks_custom_matcher(self, hook_templates):
        """Test getting all standard hooks with custom matcher."""
        all_hooks = hook_templates.get_all_standard_hooks("custom.*")

        for _event_type, matchers in all_hooks.items():
            assert matchers[0].matcher == "custom.*"

    def test_get_all_standard_hooks_specific_events(self, hook_templates):
        """Test getting specific standard hooks."""
        events = ["PreToolUse", "PostToolUse"]
        hooks = hook_templates.get_all_standard_hooks(events=events)

        assert len(hooks) == 2
        assert "PreToolUse" in hooks
        assert "PostToolUse" in hooks
        assert "SessionStart" not in hooks

    def test_get_essential_hooks(self, hook_templates):
        """Test getting essential hooks."""
        essential_hooks = hook_templates.get_essential_hooks()

        expected_events = ["PreToolUse", "PostToolUse", "SessionStart", "Stop"]

        assert len(essential_hooks) == len(expected_events)
        for event in expected_events:
            assert event in essential_hooks

        # Should not include non-essential events
        assert "Notification" not in essential_hooks
        assert "PreCompact" not in essential_hooks

    def test_get_tool_specific_hooks(self, hook_templates):
        """Test getting tool-specific hooks."""
        tool_patterns = {"file_ops": r"(Read|Write|Edit).*", "bash_ops": r"Bash.*"}

        hooks = hook_templates.get_tool_specific_hooks(tool_patterns)

        # Should default to PreToolUse and PostToolUse
        assert "PreToolUse" in hooks
        assert "PostToolUse" in hooks

        # Each event should have 2 matchers (one for each pattern)
        assert len(hooks["PreToolUse"]) == 2
        assert len(hooks["PostToolUse"]) == 2

        matchers = {m.matcher for m in hooks["PreToolUse"]}
        assert r"(Read|Write|Edit).*" in matchers
        assert r"Bash.*" in matchers

    def test_get_tool_specific_hooks_custom_events(self, hook_templates):
        """Test getting tool-specific hooks for custom events."""
        tool_patterns = {"test_pattern": ".*"}
        events = ["SessionStart", "Stop"]

        hooks = hook_templates.get_tool_specific_hooks(tool_patterns, events)

        assert "SessionStart" in hooks
        assert "Stop" in hooks
        assert "PreToolUse" not in hooks

    def test_get_performance_optimized_hooks(self, hook_templates):
        """Test getting performance-optimized hooks."""
        perf_hooks = hook_templates.get_performance_optimized_hooks()

        # Should have specific events
        expected_events = ["PreToolUse", "PostToolUse", "SessionStart", "Stop"]
        assert len(perf_hooks) == len(expected_events)

        for event in expected_events:
            assert event in perf_hooks

        # Check that timeout is optimized (should be 2, not default 5)
        pre_tool_hook = perf_hooks["PreToolUse"][0].hooks[0]
        assert pre_tool_hook.timeout == 2

        # Check that matcher is optimized for high-value tools
        matcher_pattern = perf_hooks["PreToolUse"][0].matcher
        assert "Read" in matcher_pattern
        assert "Write" in matcher_pattern
        assert "mcp__" in matcher_pattern

    def test_validate_hook_configuration_valid(self, hook_templates):
        """Test validating a valid hook configuration."""
        hooks = hook_templates.get_essential_hooks()
        validation = hook_templates.validate_hook_configuration(hooks)

        assert len(validation["errors"]) == 0
        assert len(validation["info"]) > 0  # Should find claude-hooks commands

        # Check for claude-hooks info messages
        claude_hooks_info = [msg for msg in validation["info"] if "claude-hooks" in msg]
        assert len(claude_hooks_info) > 0

    def test_validate_hook_configuration_empty(self, hook_templates):
        """Test validating empty hook configuration."""
        validation = hook_templates.validate_hook_configuration({})

        assert len(validation["errors"]) == 1
        assert "No hooks configured" in validation["errors"][0]

    def test_validate_hook_configuration_invalid_regex(self, hook_templates):
        """Test validating hook configuration with invalid regex."""
        invalid_hooks = {
            "PreToolUse": [
                {
                    "matcher": "[unclosed",  # Invalid regex
                    "hooks": [{"type": "command", "command": "test", "timeout": None, "env": None}],
                }
            ]
        }

        validation = hook_templates.validate_hook_configuration(invalid_hooks)

        assert len(validation["errors"]) > 0
        assert any("regex" in error.lower() or "invalid" in error.lower() for error in validation["errors"])

    def test_validate_hook_configuration_empty_command(self, hook_templates):
        """Test validating hook configuration with empty command."""
        invalid_hooks = {
            "PreToolUse": [
                {"matcher": ".*", "hooks": [{"type": "command", "command": "", "timeout": None, "env": None}]}
            ]
        }

        validation = hook_templates.validate_hook_configuration(invalid_hooks)

        assert len(validation["errors"]) > 0
        assert any("empty command" in error.lower() for error in validation["errors"])

    def test_validate_hook_configuration_warnings(self, hook_templates):
        """Test validating hook configuration that generates warnings."""
        warning_hooks = {
            "PreToolUse": [
                {
                    "matcher": ".*",
                    "hooks": [
                        {"type": "command", "command": "cmd1", "timeout": 15, "env": None},  # Long timeout
                        {"type": "command", "command": "cmd2", "timeout": None, "env": None},  # Multiple hooks with .*
                    ],
                }
            ]
        }

        validation = hook_templates.validate_hook_configuration(warning_hooks)

        assert len(validation["warnings"]) > 0

        # Should warn about long timeout
        timeout_warnings = [w for w in validation["warnings"] if "timeout" in w.lower()]
        assert len(timeout_warnings) > 0

        # Should warn about multiple hooks with .* matcher
        multiple_hooks_warnings = [w for w in validation["warnings"] if "multiple hooks" in w.lower()]
        assert len(multiple_hooks_warnings) > 0

    def test_validate_hook_configuration_environment_variables(self, hook_templates):
        """Test validating hook configuration with environment variable issues."""
        hooks_with_empty_env = {
            "PreToolUse": [
                {
                    "matcher": ".*",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "test",
                            "timeout": None,
                            "env": {"EMPTY_VAR": "", "VALID_VAR": "value"},
                        }
                    ],
                }
            ]
        }

        validation = hook_templates.validate_hook_configuration(hooks_with_empty_env)

        # Should warn about empty environment variable
        env_warnings = [w for w in validation["warnings"] if "environment variable" in w.lower()]
        assert len(env_warnings) > 0

    def test_get_hook_templates_info(self, hook_templates):
        """Test getting hook templates information."""
        info = hook_templates.get_hook_templates_info()

        assert "supported_events" in info
        assert "template_types" in info
        assert "default_database_url" in info
        assert "supported_matchers" in info

        # Check supported events
        expected_events = [
            "PreToolUse",
            "PostToolUse",
            "UserPromptSubmit",
            "SessionStart",
            "Stop",
            "Notification",
            "PreCompact",
            "SubagentStop",
        ]
        assert info["supported_events"] == expected_events

        # Check template types
        expected_templates = [
            "all_standard_hooks",
            "essential_hooks",
            "tool_specific_hooks",
            "performance_optimized_hooks",
        ]
        assert info["template_types"] == expected_templates

        # Check supported matchers
        assert "all_tools" in info["supported_matchers"]
        assert info["supported_matchers"]["all_tools"] == ".*"
        assert "file_operations" in info["supported_matchers"]
        assert "mcp_tools" in info["supported_matchers"]

    def test_database_url_in_commands(self, custom_db_templates):
        """Test that custom database URL appears in generated commands."""
        hooks = custom_db_templates.get_pre_tool_use_hooks()
        command = hooks[0].hooks[0].command

        assert "postgresql://user:pass@localhost/hooks" in command

        env_url = hooks[0].hooks[0].env["CLAUDE_HOOKS_DATABASE_URL"]
        assert env_url == "postgresql://user:pass@localhost/hooks"

    @pytest.mark.parametrize(
        "event_method,expected_event",
        [
            ("get_pre_tool_use_hooks", "PreToolUse"),
            ("get_post_tool_use_hooks", "PostToolUse"),
            ("get_user_prompt_submit_hooks", "UserPromptSubmit"),
            ("get_session_start_hooks", "SessionStart"),
            ("get_stop_hooks", "Stop"),
            ("get_notification_hooks", "Notification"),
            ("get_pre_compact_hooks", "PreCompact"),
            ("get_subagent_stop_hooks", "SubagentStop"),
        ],
    )
    def test_event_specific_methods(self, hook_templates, event_method, expected_event):
        """Test that event-specific methods generate correct commands."""
        method = getattr(hook_templates, event_method)
        hooks = method("test.*")

        assert len(hooks) == 1
        assert hooks[0].matcher == "test.*"

        command = hooks[0].hooks[0].command
        event_slug = expected_event.lower().replace("tooluse", "-tool-use")
        if expected_event == "UserPromptSubmit":
            event_slug = "user-prompt-submit"
        elif expected_event == "SessionStart":
            event_slug = "session-start"
        elif expected_event == "PreCompact":
            event_slug = "pre-compact"
        elif expected_event == "SubagentStop":
            event_slug = "subagent-stop"

        assert event_slug in command

    def test_hook_command_timeouts(self, hook_templates):
        """Test that different event types have appropriate timeouts."""
        # PreToolUse should have short timeout (3s)
        pre_hooks = hook_templates.get_pre_tool_use_hooks()
        assert pre_hooks[0].hooks[0].timeout == 3

        # Stop should have longer timeout (5s) for cleanup
        stop_hooks = hook_templates.get_stop_hooks()
        assert stop_hooks[0].hooks[0].timeout == 5

        # UserPromptSubmit should be fast (2s)
        prompt_hooks = hook_templates.get_user_prompt_submit_hooks()
        assert prompt_hooks[0].hooks[0].timeout == 2

    def test_performance_vs_standard_hooks(self, hook_templates):
        """Test that performance hooks are optimized compared to standard hooks."""
        standard_hooks = hook_templates.get_all_standard_hooks()
        perf_hooks = hook_templates.get_performance_optimized_hooks()

        # Performance hooks should have fewer event types
        assert len(perf_hooks) < len(standard_hooks)

        # Performance hooks should have shorter timeouts
        std_timeout = standard_hooks["PreToolUse"][0].hooks[0].timeout
        perf_timeout = perf_hooks["PreToolUse"][0].hooks[0].timeout

        assert perf_timeout < std_timeout

        # Performance hooks should have more specific matchers
        std_matcher = standard_hooks["PreToolUse"][0].matcher
        perf_matcher = perf_hooks["PreToolUse"][0].matcher

        assert std_matcher == ".*"  # Matches everything
        assert perf_matcher != ".*"  # More specific pattern
