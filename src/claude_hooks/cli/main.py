"""Main CLI entry point for Claude Hooks Framework."""

import typer

from claude_hooks import __version__
from claude_hooks.cli.capture import app as capture_app
from claude_hooks.cli.monitor import app as monitor_app
from claude_hooks.cli.query import app as query_app
from claude_hooks.cli.setup import app as setup_app
from claude_hooks.utils.logging import setup_logging

# Main Typer app
app = typer.Typer(
    name="claude-hooks",
    help="Claude Hooks Framework - Capture and analyze Claude Code lifecycle events",
    add_completion=False,
    pretty_exceptions_enable=True,
    no_args_is_help=True,
)

# Add subcommands
app.add_typer(capture_app, name="capture")
app.add_typer(query_app, name="query")
app.add_typer(setup_app, name="setup")
app.add_typer(monitor_app, name="monitor")


@app.callback()
def main(
    debug: bool = typer.Option(False, "--debug", help="Enable debug logging"),
    log_format: str = typer.Option("json", "--log-format", help="Log format (json or text)"),
    version: bool = typer.Option(False, "--version", help="Show version and exit"),
):
    """Claude Hooks Framework - Capture and analyze Claude Code lifecycle events.

    This framework provides tools to capture, store, and analyze Claude Code
    lifecycle events for better understanding of AI-assisted development workflows.

    Example usage:
        claude-hooks capture pre-tool-use < event_data.json
        claude-hooks query list --type PreToolUse --limit 10
        claude-hooks monitor live --refresh 1.0
    """
    if version:
        typer.echo(f"claude-hooks {__version__}")
        raise typer.Exit()

    # Setup logging
    log_level = "DEBUG" if debug else "INFO"
    setup_logging(level=log_level, format_type=log_format)


@app.command("init")
def init_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL (default: sqlite:///claude_events.db)"),
):
    """Initialize Claude Hooks Framework.

    Sets up the database and creates necessary tables for event storage.
    This command should be run once before using the framework.

    Args:
        database_url: Database URL for storage

    Example:
        claude-hooks init
        claude-hooks init --db postgresql://user:pass@localhost/claude_events
    """
    import asyncio

    from claude_hooks.core.storage import AsyncStorageManager

    async def _init_async():
        storage = AsyncStorageManager(database_url)
        try:
            await storage.initialize()
            typer.echo("✅ Claude Hooks Framework initialized successfully!")
            typer.echo(f"📁 Database: {storage.database_url}")
        except Exception as e:
            typer.echo(f"❌ Initialization failed: {e}", err=True)
            raise typer.Exit(1) from e
        finally:
            await storage.close()

    asyncio.run(_init_async())


@app.command("status")
def status_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
):
    """Show Claude Hooks Framework status and statistics.

    Displays current status including database connection, event counts,
    and basic statistics about captured events.

    Args:
        database_url: Database URL to check

    Example:
        claude-hooks status
        claude-hooks status --db postgresql://user:pass@localhost/claude_events
    """
    import asyncio

    from claude_hooks.core.storage import AsyncStorageManager

    async def _status_async():
        storage = AsyncStorageManager(database_url)
        try:
            await storage.initialize()
            stats = await storage.get_overall_stats()

            typer.echo("🔍 Claude Hooks Framework Status")
            typer.echo("=" * 35)
            typer.echo(f"📁 Database: {storage.database_url}")
            typer.echo(f"📊 Total Events: {stats['total_events']:,}")
            typer.echo(f"🔗 Total Sessions: {stats['total_sessions']:,}")
            typer.echo(f"🔧 PreToolUse Events: {stats['pre_tool_use_count']:,}")

            if stats["top_tools"]:
                typer.echo("\n🛠️  Top Tools:")
                for tool_name, count in stats["top_tools"]:
                    typer.echo(f"   {tool_name}: {count:,} uses")

            typer.echo("\n✅ Framework is operational")

        except Exception as e:
            typer.echo(f"❌ Status check failed: {e}", err=True)
            typer.echo("💡 Try running 'claude-hooks init' first")
            raise typer.Exit(1) from e
        finally:
            await storage.close()

    asyncio.run(_status_async())


@app.command("version")
def version_command():
    """Show version information.

    Displays the current version of Claude Hooks Framework.

    Example:
        claude-hooks version
    """
    typer.echo(f"claude-hooks {__version__}")


if __name__ == "__main__":
    app()
