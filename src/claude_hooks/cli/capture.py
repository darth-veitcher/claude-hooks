"""CLI capture commands for Claude events."""

import asyncio
import json
import sys

import structlog
import typer

from claude_hooks.core.events import ClaudeEvent
from claude_hooks.core.storage import AsyncStorageManager
from claude_hooks.utils.json_utils import parse_event_payload

logger = structlog.get_logger()
app = typer.Typer(name="capture", help="Event capture commands (called by Claude)")


def read_stdin_json() -> dict:
    """Read and parse JSON data from stdin.

    Returns:
        dict: Parsed JSON data from stdin

    Raises:
        SystemExit: If no data provided, empty input, or invalid JSON

    Example:
        ```bash
        echo '{"session_id": "test"}' | claude-hooks capture pre-tool-use
        ```
    """
    try:
        if sys.stdin.isatty():
            typer.echo("Error: No JSON data provided via stdin", err=True)
            raise typer.Exit(1)

        raw_data = sys.stdin.read()
        if not raw_data.strip():
            typer.echo("Error: Empty input from stdin", err=True)
            raise typer.Exit(1)

        return json.loads(raw_data)
    except json.JSONDecodeError as e:
        typer.echo(f"Error: Invalid JSON input: {e}", err=True)
        raise typer.Exit(1) from e


async def _capture_event_async(event_type: str, db_url: str | None) -> None:
    """Async helper for capturing events.

    Args:
        event_type: Type of the event (e.g., "PreToolUse", "PostToolUse")
        db_url: Optional database URL override

    Raises:
        SystemExit: If event capture fails

    Example:
        ```python
        await _capture_event_async("PreToolUse", "sqlite:///events.db")
        ```
    """
    raw_payload = read_stdin_json()

    try:
        # Parse and validate payload
        payload = parse_event_payload(event_type, raw_payload)
        event = ClaudeEvent(event_type=event_type, payload=payload, raw_payload=raw_payload)

        # Store in database
        storage = AsyncStorageManager(db_url)
        await storage.initialize()
        try:
            await storage.store_event(event)

            logger.info(
                f"{event_type} event captured successfully", session_id=payload.session_id, event_id=event.event_id
            )

        finally:
            await storage.close()

    except Exception as e:
        logger.error(f"Failed to capture {event_type} event", error=str(e))
        raise typer.Exit(1) from e


@app.command("pre-tool-use")
def capture_pre_tool_use(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture PreToolUse events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "tool_name": "Bash", ...}' | \\
            claude-hooks capture pre-tool-use
        ```
    """
    asyncio.run(_capture_event_async("PreToolUse", db))


@app.command("post-tool-use")
def capture_post_tool_use(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture PostToolUse events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "tool_name": "Bash", "tool_response": {...}}' | \\
            claude-hooks capture post-tool-use
        ```
    """
    asyncio.run(_capture_event_async("PostToolUse", db))


@app.command("notification")
def capture_notification(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture Notification events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "message": "Task completed"}' | \\
            claude-hooks capture notification
        ```
    """
    asyncio.run(_capture_event_async("Notification", db))


@app.command("session-start")
def capture_session_start(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture SessionStart events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "source": "startup"}' | \\
            claude-hooks capture session-start
        ```
    """
    asyncio.run(_capture_event_async("SessionStart", db))


@app.command("session-end")
def capture_session_end(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture SessionEnd events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "reason": "user_exit"}' | \\
            claude-hooks capture session-end
        ```
    """
    asyncio.run(_capture_event_async("SessionEnd", db))


@app.command("stop")
def capture_stop(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture Stop events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "reason": "user_stop"}' | \\
            claude-hooks capture stop
        ```
    """
    asyncio.run(_capture_event_async("Stop", db))


@app.command("user-prompt-submit")
def capture_user_prompt_submit(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture UserPromptSubmit events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "prompt": "Write a function"}' | \\
            claude-hooks capture user-prompt-submit
        ```
    """
    asyncio.run(_capture_event_async("UserPromptSubmit", db))


@app.command("pre-compact")
def capture_pre_compact(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture PreCompact events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "context_size": 50000}' | \\
            claude-hooks capture pre-compact
        ```
    """
    asyncio.run(_capture_event_async("PreCompact", db))


@app.command("subagent-stop")
def capture_subagent_stop(db: str | None = typer.Option(None, "--db", help="Database URL")):
    """Capture SubagentStop events (called by Claude).

    Reads JSON event data from stdin and stores it in the database.
    This command is typically called automatically by Claude Code hooks.

    Args:
        db: Optional database URL override

    Example:
        ```bash
        echo '{"session_id": "sess_123", "subagent_id": "agent_123", "reason": "completed"}' | \\
            claude-hooks capture subagent-stop
        ```
    """
    asyncio.run(_capture_event_async("SubagentStop", db))


if __name__ == "__main__":
    app()
