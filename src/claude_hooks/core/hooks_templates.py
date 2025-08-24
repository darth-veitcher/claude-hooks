"""Hook templates for Claude Code events."""

import os

from claude_hooks.core.settings import HookCommand, HookMatcher


class HookTemplates:
    """Templates for Claude Code event hooks.

    Provides standardized hook configurations for all supported Claude Code events
    with configurable database URLs and matcher patterns.
    """

    def __init__(self, database_url: str | None = None):
        """Initialize hook templates.

        Args:
            database_url: Custom database URL, or None to use environment variable
        """
        self.database_url = database_url or os.getenv(
            "CLAUDE_HOOKS_DATABASE_URL", "sqlite+aiosqlite:///~/.claude-hooks/events.db"
        )

    def _create_capture_command(self, event_type: str, timeout: int = 5) -> HookCommand:
        """Create a standardized capture command for an event type.

        Args:
            event_type: Claude Code event type (e.g., 'pre-tool-use')
            timeout: Command timeout in seconds

        Returns:
            Configured hook command
        """
        return HookCommand(
            type="command",
            command=f'claude-hooks capture {event_type} --db "{self.database_url}"',
            timeout=timeout,
            env={
                "CLAUDE_HOOKS_DATABASE_URL": self.database_url,
                "PYTHONUNBUFFERED": "1",  # Ensure immediate output
            },
        )

    def get_pre_tool_use_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate PreToolUse event hooks.

        Captures tool invocation events before tool execution.

        Args:
            matcher: Regex pattern to match tool names (default: all tools)

        Returns:
            List of hook matchers for PreToolUse events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("pre-tool-use", timeout=3)])]

    def get_post_tool_use_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate PostToolUse event hooks.

        Captures tool completion events after tool execution.

        Args:
            matcher: Regex pattern to match tool names (default: all tools)

        Returns:
            List of hook matchers for PostToolUse events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("post-tool-use", timeout=3)])]

    def get_user_prompt_submit_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate UserPromptSubmit event hooks.

        Captures user prompt submission events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for UserPromptSubmit events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("user-prompt-submit", timeout=2)])]

    def get_session_start_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate SessionStart event hooks.

        Captures session initialization events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for SessionStart events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("session-start", timeout=2)])]

    def get_stop_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate Stop event hooks.

        Captures session termination events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for Stop events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("stop", timeout=5)])]

    def get_notification_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate Notification event hooks.

        Captures notification events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for Notification events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("notification", timeout=2)])]

    def get_pre_compact_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate PreCompact event hooks.

        Captures context compaction events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for PreCompact events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("pre-compact", timeout=3)])]

    def get_subagent_stop_hooks(self, matcher: str = ".*") -> list[HookMatcher]:
        """Generate SubagentStop event hooks.

        Captures sub-agent termination events.

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            List of hook matchers for SubagentStop events
        """
        return [HookMatcher(matcher=matcher, hooks=[self._create_capture_command("subagent-stop", timeout=3)])]

    def get_all_standard_hooks(
        self, matcher: str = ".*", events: list[str] | None = None
    ) -> dict[str, list[HookMatcher]]:
        """Generate hooks for all standard Claude Code events.

        Args:
            matcher: Regex pattern to match (default: all)
            events: Specific events to include, or None for all

        Returns:
            Dictionary mapping event types to hook matchers
        """
        all_events = {
            "PreToolUse": self.get_pre_tool_use_hooks(matcher),
            "PostToolUse": self.get_post_tool_use_hooks(matcher),
            "UserPromptSubmit": self.get_user_prompt_submit_hooks(matcher),
            "SessionStart": self.get_session_start_hooks(matcher),
            "Stop": self.get_stop_hooks(matcher),
            "Notification": self.get_notification_hooks(matcher),
            "PreCompact": self.get_pre_compact_hooks(matcher),
            "SubagentStop": self.get_subagent_stop_hooks(matcher),
        }

        if events:
            return {event: all_events[event] for event in events if event in all_events}

        return all_events

    def get_essential_hooks(self, matcher: str = ".*") -> dict[str, list[HookMatcher]]:
        """Generate hooks for essential Claude Code events.

        Includes only the most important events for basic monitoring:
        - PreToolUse: Tool invocations
        - PostToolUse: Tool completions
        - SessionStart: Session initialization
        - Stop: Session termination

        Args:
            matcher: Regex pattern to match (default: all)

        Returns:
            Dictionary mapping essential event types to hook matchers
        """
        return {
            "PreToolUse": self.get_pre_tool_use_hooks(matcher),
            "PostToolUse": self.get_post_tool_use_hooks(matcher),
            "SessionStart": self.get_session_start_hooks(matcher),
            "Stop": self.get_stop_hooks(matcher),
        }

    def get_tool_specific_hooks(
        self, tool_patterns: dict[str, str], events: list[str] | None = None
    ) -> dict[str, list[HookMatcher]]:
        """Generate hooks for specific tool patterns.

        Allows different matchers for different tools, useful for:
        - Monitoring specific high-value tools
        - Different timeout settings for different tool types
        - Selective monitoring based on tool performance

        Args:
            tool_patterns: Dictionary mapping tool pattern names to regex patterns
            events: Specific events to include, or None for PreToolUse and PostToolUse

        Returns:
            Dictionary mapping event types to hook matchers

        Example:
            tool_patterns = {
                "file_ops": r"(Read|Write|Edit).*",
                "ai_tools": r"(mcp__.*|WebSearch|WebFetch)",
                "git_ops": r"(Bash.*git|mcp__git__.*)"`
            }
        """
        target_events = events or ["PreToolUse", "PostToolUse"]
        result = {}

        for event_type in target_events:
            matchers = []
            for _pattern_name, pattern in tool_patterns.items():
                if event_type == "PreToolUse":
                    hooks = self.get_pre_tool_use_hooks(pattern)
                elif event_type == "PostToolUse":
                    hooks = self.get_post_tool_use_hooks(pattern)
                elif event_type == "UserPromptSubmit":
                    hooks = self.get_user_prompt_submit_hooks(pattern)
                elif event_type == "SessionStart":
                    hooks = self.get_session_start_hooks(pattern)
                elif event_type == "Stop":
                    hooks = self.get_stop_hooks(pattern)
                elif event_type == "Notification":
                    hooks = self.get_notification_hooks(pattern)
                elif event_type == "PreCompact":
                    hooks = self.get_pre_compact_hooks(pattern)
                elif event_type == "SubagentStop":
                    hooks = self.get_subagent_stop_hooks(pattern)
                else:
                    continue

                matchers.extend(hooks)

            if matchers:
                result[event_type] = matchers

        return result

    def get_performance_optimized_hooks(self) -> dict[str, list[HookMatcher]]:
        """Generate performance-optimized hooks for production use.

        Uses specific tool patterns and shorter timeouts for better performance:
        - Only monitors high-value tools
        - Reduced timeouts
        - Focuses on essential events

        Returns:
            Dictionary mapping event types to optimized hook matchers
        """
        # High-value tools worth monitoring
        high_value_tools = r"(Read|Write|Edit|MultiEdit|Bash|mcp__.*|WebSearch|WebFetch|Grep|Glob)"

        return {
            "PreToolUse": [
                HookMatcher(
                    matcher=high_value_tools,
                    hooks=[
                        HookCommand(
                            type="command",
                            command=f'claude-hooks capture pre-tool-use --db "{self.database_url}"',
                            timeout=2,  # Shorter timeout
                            env={
                                "CLAUDE_HOOKS_DATABASE_URL": self.database_url,
                                "PYTHONUNBUFFERED": "1",
                            },
                        )
                    ],
                )
            ],
            "PostToolUse": [
                HookMatcher(
                    matcher=high_value_tools,
                    hooks=[
                        HookCommand(
                            type="command",
                            command=f'claude-hooks capture post-tool-use --db "{self.database_url}"',
                            timeout=2,  # Shorter timeout
                            env={
                                "CLAUDE_HOOKS_DATABASE_URL": self.database_url,
                                "PYTHONUNBUFFERED": "1",
                            },
                        )
                    ],
                )
            ],
            "SessionStart": self.get_session_start_hooks(),
            "Stop": self.get_stop_hooks(),
        }

    def validate_hook_configuration(self, hooks) -> dict[str, list[str]]:
        """Validate a hook configuration for potential issues.

        Args:
            hooks: Hook configuration to validate (can be dict or HookMatcher objects)

        Returns:
            Dictionary with validation results:
            - 'errors': List of error messages
            - 'warnings': List of warning messages
            - 'info': List of informational messages
        """
        result = {"errors": [], "warnings": [], "info": []}

        if not hooks:
            result["errors"].append("No hooks configured")
            return result

        for event_type, matchers in hooks.items():
            if not matchers:
                result["warnings"].append(f"No matchers configured for {event_type}")
                continue

            for matcher_obj in matchers:
                # Handle both dict and HookMatcher objects
                if isinstance(matcher_obj, dict):
                    matcher_pattern = matcher_obj["matcher"]
                    hooks_list = matcher_obj["hooks"]
                else:
                    matcher_pattern = matcher_obj.matcher
                    hooks_list = matcher_obj.hooks

                # Validate regex pattern
                try:
                    import re

                    re.compile(matcher_pattern)
                except re.error as e:
                    result["errors"].append(f"Invalid regex '{matcher_pattern}' in {event_type}: {e}")

                # Check for potential performance issues
                if matcher_pattern == ".*" and len(hooks_list) > 1:
                    result["warnings"].append(
                        f"Multiple hooks with '.*' matcher in {event_type} may impact performance"
                    )

                for hook_obj in hooks_list:
                    # Handle both dict and HookCommand objects
                    if isinstance(hook_obj, dict):
                        command = hook_obj["command"]
                        timeout = hook_obj.get("timeout")
                        env = hook_obj.get("env")
                    else:
                        command = hook_obj.command
                        timeout = hook_obj.timeout
                        env = hook_obj.env

                    # Validate command exists
                    if not command or not command.strip():
                        result["errors"].append(f"Empty command in {event_type}")

                    # Check for claude-hooks command
                    if "claude-hooks" in command:
                        result["info"].append(f"Claude Hooks command found in {event_type}: {command}")

                    # Check timeout settings
                    if timeout and timeout > 10:
                        result["warnings"].append(f"Long timeout ({timeout}s) in {event_type} may impact performance")

                    # Check environment variables
                    if env:
                        for env_var, value in env.items():
                            if not value:
                                result["warnings"].append(f"Empty environment variable {env_var} in {event_type}")

        return result

    def get_hook_templates_info(self) -> dict[str, any]:
        """Get information about available hook templates.

        Returns:
            Dictionary with template information and capabilities
        """
        return {
            "supported_events": [
                "PreToolUse",
                "PostToolUse",
                "UserPromptSubmit",
                "SessionStart",
                "Stop",
                "Notification",
                "PreCompact",
                "SubagentStop",
            ],
            "template_types": [
                "all_standard_hooks",
                "essential_hooks",
                "tool_specific_hooks",
                "performance_optimized_hooks",
            ],
            "default_database_url": self.database_url,
            "default_timeout": 5,
            "supported_matchers": {
                "all_tools": ".*",
                "file_operations": r"(Read|Write|Edit|MultiEdit)",
                "bash_commands": r"Bash.*",
                "mcp_tools": r"mcp__.*",
                "web_tools": r"(WebSearch|WebFetch)",
                "search_tools": r"(Grep|Glob)",
            },
        }
