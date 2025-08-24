"""Monitor CLI for Claude Hooks Framework - Real-time monitoring and live dashboards."""

import asyncio
import time
from datetime import datetime
from typing import Any

import typer
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from claude_hooks.core.storage import AsyncStorageManager

# Create the monitor app
app = typer.Typer(
    name="monitor",
    help="Real-time monitoring and dashboards for Claude Hooks Framework",
    add_completion=False,
)

console = Console()


def format_timestamp(timestamp: float) -> str:
    """Format Unix timestamp to readable string.

    Args:
        timestamp: Unix timestamp

    Returns:
        Formatted datetime string
    """
    return datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")


def create_stats_panel(stats: dict[str, Any]) -> Panel:
    """Create statistics panel for live dashboard.

    Args:
        stats: Statistics dictionary from storage

    Returns:
        Rich Panel with formatted statistics
    """
    stats_text = Text()
    stats_text.append(f"📊 Total Events: {stats['total_events']:,}\n", style="cyan")
    stats_text.append(f"🔗 Total Sessions: {stats['total_sessions']:,}\n", style="green")
    stats_text.append(f"🔧 PreToolUse Events: {stats['pre_tool_use_count']:,}\n", style="yellow")

    if stats["top_tools"]:
        stats_text.append("\n🛠️  Top Tools:\n", style="bold white")
        for tool, count in stats["top_tools"][:5]:
            stats_text.append(f"   • {tool}: {count:,} uses\n", style="dim white")

    return Panel(stats_text, title="📈 Live Statistics", border_style="blue")


def create_events_table(events: list[Any]) -> Table:
    """Create events table for live dashboard.

    Args:
        events: List of recent events

    Returns:
        Rich Table with formatted events
    """
    table = Table(title="🔄 Recent Events", show_header=True, header_style="bold magenta")
    table.add_column("Time", style="green", min_width=8)
    table.add_column("Type", style="yellow", min_width=12)
    table.add_column("Session", style="blue", min_width=10)
    table.add_column("Tool", style="red", min_width=8)
    table.add_column("Details", style="white", min_width=25)

    for event in events[:10]:  # Show last 10 events
        details = ""
        if hasattr(event, "tool_input") and event.tool_input:
            if isinstance(event.tool_input, dict):
                if "command" in event.tool_input:
                    details = str(event.tool_input["command"])[:30]
                elif "file_path" in event.tool_input:
                    details = f"File: {str(event.tool_input['file_path'])[:25]}"
                else:
                    details = str(event.tool_input)[:30]
        elif hasattr(event, "notification_message") and event.notification_message:
            details = str(event.notification_message)[:30]

        table.add_row(
            format_timestamp(event.timestamp),
            event.event_type,
            str(event.session_id)[:10],
            event.tool_name or "",
            details,
        )

    return table


@app.command("live")
def live_monitor(
    refresh: float = typer.Option(1.0, "--refresh", help="Refresh interval in seconds"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Real-time live monitoring dashboard.

    Display a continuously updating dashboard with statistics, recent events,
    and system status in a Rich Live interface.

    Args:
        refresh: Update interval in seconds (default: 1.0)
        database_url: Database connection URL

    Example:
        claude-hooks monitor live
        claude-hooks monitor live --refresh 0.5
        claude-hooks monitor live --db postgresql://user:pass@localhost/claude_events
    """
    asyncio.run(_live_monitor_async(refresh, database_url))


async def _live_monitor_async(refresh: float, database_url: str | None) -> None:
    """Async implementation of live monitor."""
    storage = AsyncStorageManager(database_url)

    try:
        await storage.initialize()
        console.print("🚀 [green]Starting live monitoring dashboard...[/green]")
        console.print("💡 Press Ctrl+C to exit")

        # Create layout
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=1),
            Layout(name="body"),
        )
        layout["body"].split_row(
            Layout(name="stats", ratio=1),
            Layout(name="events", ratio=2),
        )

        # Header
        layout["header"].update(
            Panel(
                Text(f"🔍 Claude Hooks Live Monitor - {storage.database_url}", justify="center"),
                style="bold white on blue",
            )
        )

        with Live(layout, refresh_per_second=1 / refresh, screen=True):
            try:
                while True:
                    # Get fresh data
                    stats = await storage.get_overall_stats()
                    events = await storage.get_events(limit=10)

                    # Update layout
                    layout["stats"].update(create_stats_panel(stats))
                    layout["events"].update(create_events_table(events))

                    # Sleep for refresh interval
                    time.sleep(refresh)

            except KeyboardInterrupt:
                console.print("\n✅ [green]Live monitoring stopped[/green]")

    except Exception as e:
        console.print(f"❌ [red]Failed to connect to database: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("stats")
def stats_monitor(
    refresh: float | None = typer.Option(None, "--refresh", help="Auto-refresh interval in seconds"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Monitor statistics with optional auto-refresh.

    Display database statistics with optional continuous refresh for
    monitoring system activity over time.

    Args:
        refresh: Auto-refresh interval in seconds (None for single display)
        database_url: Database connection URL

    Example:
        claude-hooks monitor stats
        claude-hooks monitor stats --refresh 5.0
        claude-hooks monitor stats --db postgresql://user:pass@localhost/claude_events
    """
    asyncio.run(_stats_monitor_async(refresh, database_url))


async def _stats_monitor_async(refresh: float | None, database_url: str | None) -> None:
    """Async implementation of stats monitor."""
    storage = AsyncStorageManager(database_url)

    try:
        await storage.initialize()

        if refresh is None:
            # Single display
            stats = await storage.get_overall_stats()
            _display_stats(stats, storage.database_url)
        else:
            # Continuous refresh
            console.print("📊 [bold]Real-time Statistics Monitor[/bold]")
            console.print(f"🔄 Refreshing every {refresh} seconds")
            console.print("💡 Press Ctrl+C to exit\n")

            try:
                while True:
                    # Clear screen and show stats
                    console.clear()
                    stats = await storage.get_overall_stats()
                    _display_stats(stats, storage.database_url, show_time=True)

                    time.sleep(refresh)

            except KeyboardInterrupt:
                console.print("\n✅ [green]Statistics monitoring stopped[/green]")

    except Exception as e:
        console.print(f"❌ [red]Failed to get statistics: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


def _display_stats(stats: dict[str, Any], database_url: str, show_time: bool = False) -> None:
    """Display statistics in formatted output."""
    if show_time:
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        console.print(f"⏰ Last Updated: {current_time}\n")

    console.print("📊 [bold]Claude Hooks Statistics[/bold]")
    console.print("=" * 50)
    console.print(f"📁 Database: {database_url}")
    console.print(f"📈 Total Events: [bold cyan]{stats['total_events']:,}[/bold cyan]")
    console.print(f"🔗 Total Sessions: [bold green]{stats['total_sessions']:,}[/bold green]")
    console.print(f"🔧 PreToolUse Events: [bold yellow]{stats['pre_tool_use_count']:,}[/bold yellow]")

    if stats["top_tools"]:
        console.print("\n🛠️  [bold]Top Tools by Usage:[/bold]")
        for i, (tool_name, count) in enumerate(stats["top_tools"], 1):
            console.print(f"   {i}. [bold]{tool_name}[/bold]: {count:,} uses")

    # Calculate additional metrics
    if stats["total_sessions"] > 0:
        avg_events_per_session = stats["total_events"] / stats["total_sessions"]
        console.print(f"\n📊 Average Events per Session: [bold]{avg_events_per_session:.1f}[/bold]")


@app.command("events")
def events_monitor(
    event_type: str | None = typer.Option(None, "--type", help="Filter by event type"),
    limit: int = typer.Option(20, "--limit", help="Number of events to show"),
    refresh: float = typer.Option(2.0, "--refresh", help="Refresh interval in seconds"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Monitor recent events with continuous refresh.

    Display a continuously updating feed of the most recent events
    with optional filtering by event type.

    Args:
        event_type: Filter by event type (PreToolUse, PostToolUse, etc.)
        limit: Maximum number of events to display
        refresh: Update interval in seconds
        database_url: Database connection URL

    Example:
        claude-hooks monitor events
        claude-hooks monitor events --type PreToolUse --limit 10
        claude-hooks monitor events --refresh 1.0
    """
    asyncio.run(_events_monitor_async(event_type, limit, refresh, database_url))


async def _events_monitor_async(event_type: str | None, limit: int, refresh: float, database_url: str | None) -> None:
    """Async implementation of events monitor."""
    storage = AsyncStorageManager(database_url)

    try:
        await storage.initialize()

        console.print("📡 [bold]Real-time Events Monitor[/bold]")
        if event_type:
            console.print(f"🔍 Filtering: {event_type}")
        console.print(f"📊 Showing: {limit} most recent events")
        console.print(f"🔄 Refreshing every {refresh} seconds")
        console.print("💡 Press Ctrl+C to exit\n")

        try:
            while True:
                # Get fresh events
                events = await storage.get_events(event_type=event_type, limit=limit)

                # Clear screen and display events
                console.clear()
                console.print(f"📡 [bold]Events Monitor - {datetime.now().strftime('%H:%M:%S')}[/bold]\n")

                if not events:
                    console.print("📭 No events found matching criteria")
                else:
                    table = create_events_table(events)
                    console.print(table)

                time.sleep(refresh)

        except KeyboardInterrupt:
            console.print("\n✅ [green]Events monitoring stopped[/green]")

    except Exception as e:
        console.print(f"❌ [red]Failed to monitor events: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("tail")
def tail_events(
    lines: int = typer.Option(10, "--lines", "-n", help="Number of recent events to show"),
    follow: bool = typer.Option(False, "--follow", "-f", help="Follow mode (like tail -f)"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Tail recent events (similar to Unix tail command).

    Show the most recent events, with optional follow mode for continuous
    monitoring of new events as they arrive.

    Args:
        lines: Number of recent events to show (default: 10)
        follow: Enable follow mode for continuous tailing
        database_url: Database connection URL

    Example:
        claude-hooks monitor tail
        claude-hooks monitor tail --lines 20
        claude-hooks monitor tail --follow
    """
    asyncio.run(_tail_events_async(lines, follow, database_url))


async def _tail_events_async(lines: int, follow: bool, database_url: str | None) -> None:
    """Async implementation of tail events."""
    storage = AsyncStorageManager(database_url)

    try:
        await storage.initialize()

        if not follow:
            # Single display
            events = await storage.get_events(limit=lines)
            if events:
                table = create_events_table(events)
                console.print(table)
            else:
                console.print("📭 No events found")
        else:
            # Follow mode
            console.print(f"📊 [bold]Tailing {lines} events (follow mode)[/bold]")
            console.print("💡 Press Ctrl+C to exit\n")

            last_event_id = None

            try:
                while True:
                    events = await storage.get_events(limit=lines)

                    if events:
                        # Check if there are new events
                        latest_event_id = events[0].event_id
                        if last_event_id is None or latest_event_id != last_event_id:
                            console.clear()
                            table = create_events_table(events)
                            console.print(table)
                            last_event_id = latest_event_id

                    time.sleep(1.0)  # Check for new events every second

            except KeyboardInterrupt:
                console.print("\n✅ [green]Tail monitoring stopped[/green]")

    except Exception as e:
        console.print(f"❌ [red]Failed to tail events: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()
