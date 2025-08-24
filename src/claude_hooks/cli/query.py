"""Query CLI for Claude Hooks Framework - List, analyze and export captured events."""

import asyncio
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from claude_hooks.core.storage import AsyncStorageManager

# Create the query app
app = typer.Typer(
    name="query",
    help="Query and analyze captured Claude events",
    add_completion=False,
)

console = Console()


def format_timestamp(timestamp: float) -> str:
    """Format Unix timestamp to readable string.

    Args:
        timestamp: Unix timestamp

    Returns:
        Formatted datetime string

    Example:
        >>> format_timestamp(1692800000.0)
        '2023-08-23 12:00:00'
    """
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")


def truncate_text(text: str | None, max_length: int = 50) -> str:
    """Truncate text for table display.

    Args:
        text: Text to truncate
        max_length: Maximum length before truncation

    Returns:
        Truncated text with ellipsis if needed

    Example:
        >>> truncate_text("This is a very long text", 10)
        'This is a...'
    """
    if not text:
        return ""
    return text if len(text) <= max_length else text[: max_length - 3] + "..."


@app.command("list")
def list_events(
    event_type: str | None = typer.Option(None, "--type", help="Filter by event type (PreToolUse, PostToolUse, etc.)"),
    session_id: str | None = typer.Option(None, "--session", help="Filter by session ID"),
    tool_name: str | None = typer.Option(None, "--tool", help="Filter by tool name"),
    limit: int = typer.Option(20, "--limit", help="Maximum number of events to display"),
    offset: int = typer.Option(0, "--offset", help="Number of events to skip"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """List captured Claude events with rich table formatting.

    Display captured events in a formatted table with optional filtering.
    Events are shown in reverse chronological order (newest first).

    Args:
        event_type: Filter by event type
        session_id: Filter by session ID
        tool_name: Filter by tool name
        limit: Maximum events to display
        offset: Number of events to skip for pagination
        database_url: Database connection URL

    Example:
        claude-hooks query list --type PreToolUse --limit 10
        claude-hooks query list --session sess_123 --tool Bash
    """
    asyncio.run(_list_events_async(event_type, session_id, tool_name, limit, offset, database_url))


async def _list_events_async(
    event_type: str | None,
    session_id: str | None,
    tool_name: str | None,
    limit: int,
    offset: int,
    database_url: str | None,
) -> None:
    """Async implementation of list events command."""
    storage = AsyncStorageManager(database_url)
    try:
        await storage.initialize()

        events = await storage.get_events(
            event_type=event_type,
            session_id=session_id,
            tool_name=tool_name,
            limit=limit,
            offset=offset,
        )

        if not events:
            console.print("📭 No events found matching the criteria")
            return

        # Create rich table
        table = Table(
            title=f"📋 Claude Events ({len(events)} of {limit} max)",
            show_header=True,
            header_style="bold magenta",
        )

        table.add_column("Event ID", style="cyan", min_width=15)
        table.add_column("Timestamp", style="green", min_width=19)
        table.add_column("Type", style="yellow", min_width=12)
        table.add_column("Session", style="blue", min_width=10)
        table.add_column("Tool", style="red", min_width=8)
        table.add_column("Details", style="white", min_width=30)

        for event in events:
            # Prepare details based on event type
            details = ""
            if event.tool_name and event.tool_input:
                # Show tool input summary
                if isinstance(event.tool_input, dict):
                    if "command" in event.tool_input:
                        details = f"cmd: {truncate_text(event.tool_input['command'], 30)}"
                    elif "file_path" in event.tool_input:
                        details = f"file: {truncate_text(event.tool_input['file_path'], 30)}"
                    else:
                        details = truncate_text(str(event.tool_input), 30)
                else:
                    details = truncate_text(str(event.tool_input), 30)
            elif event.notification_message:
                details = truncate_text(event.notification_message, 30)

            table.add_row(
                truncate_text(event.event_id, 15),
                format_timestamp(event.timestamp),
                event.event_type,
                truncate_text(event.session_id, 10),
                event.tool_name or "",
                details,
            )

        console.print(table)

        # Show pagination info
        if len(events) == limit:
            console.print(f"💡 Use --offset {offset + limit} to see more events")

    except Exception as e:
        console.print(f"❌ Error listing events: {e}", style="red")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("stats")
def show_stats(
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Show overall statistics about captured events.

    Display comprehensive statistics including total events, sessions,
    event type distributions, and most frequently used tools.

    Args:
        database_url: Database connection URL

    Example:
        claude-hooks query stats
        claude-hooks query stats --db postgresql://user:pass@host/db
    """
    asyncio.run(_show_stats_async(database_url))


async def _show_stats_async(database_url: str | None) -> None:
    """Async implementation of stats command."""
    storage = AsyncStorageManager(database_url)
    try:
        await storage.initialize()

        stats = await storage.get_overall_stats()

        console.print("📊 [bold]Claude Hooks Statistics[/bold]")
        console.print("=" * 50)
        console.print(f"📈 Total Events: [bold cyan]{stats['total_events']:,}[/bold cyan]")
        console.print(f"🔗 Total Sessions: [bold green]{stats['total_sessions']:,}[/bold green]")
        console.print(f"🔧 PreToolUse Events: [bold yellow]{stats['pre_tool_use_count']:,}[/bold yellow]")

        if stats["top_tools"]:
            console.print("\n🛠️  [bold]Top Tools by Usage:[/bold]")
            for i, (tool_name, count) in enumerate(stats["top_tools"], 1):
                console.print(f"   {i}. [bold]{tool_name}[/bold]: {count:,} uses")

        # Calculate additional stats
        if stats["total_sessions"] > 0:
            avg_events_per_session = stats["total_events"] / stats["total_sessions"]
            console.print(f"\n📊 Average Events per Session: [bold]{avg_events_per_session:.1f}[/bold]")

    except Exception as e:
        console.print(f"❌ Error getting statistics: {e}", style="red")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("session")
def analyze_session(
    session_id: str = typer.Argument(..., help="Session ID to analyze"),
    limit: int = typer.Option(100, "--limit", help="Maximum events to analyze"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Analyze events for a specific Claude session.

    Show detailed analysis of all events within a specific Claude session,
    including timeline, tool usage patterns, and session duration.

    Args:
        session_id: Claude session ID to analyze
        limit: Maximum number of events to include
        database_url: Database connection URL

    Example:
        claude-hooks query session sess_abc123
        claude-hooks query session sess_456 --limit 50
    """
    asyncio.run(_analyze_session_async(session_id, limit, database_url))


async def _analyze_session_async(session_id: str, limit: int, database_url: str | None) -> None:
    """Async implementation of session analysis command."""
    storage = AsyncStorageManager(database_url)
    try:
        await storage.initialize()

        events = await storage.get_events(session_id=session_id, limit=limit)

        if not events:
            console.print(f"📭 No events found for session: {session_id}")
            return

        # Sort events chronologically for timeline analysis
        events_sorted = sorted(events, key=lambda e: e.timestamp)

        console.print(f"🔍 [bold]Session Analysis: {session_id}[/bold]")
        console.print("=" * 60)

        # Basic session info
        start_time = events_sorted[0].timestamp
        end_time = events_sorted[-1].timestamp
        duration = end_time - start_time

        console.print(f"📅 Start Time: {format_timestamp(start_time)}")
        console.print(f"⏰ End Time: {format_timestamp(end_time)}")
        console.print(f"⏱️  Duration: {duration:.1f} seconds ({duration / 60:.1f} minutes)")
        console.print(f"📊 Total Events: {len(events)}")

        # Event type breakdown
        event_types = {}
        tool_usage = {}

        for event in events:
            event_types[event.event_type] = event_types.get(event.event_type, 0) + 1
            if event.tool_name:
                tool_usage[event.tool_name] = tool_usage.get(event.tool_name, 0) + 1

        console.print("\n📋 [bold]Event Types:[/bold]")
        for event_type, count in event_types.items():
            console.print(f"   {event_type}: {count}")

        if tool_usage:
            console.print("\n🛠️  [bold]Tools Used:[/bold]")
            for tool, count in sorted(tool_usage.items(), key=lambda x: x[1], reverse=True):
                console.print(f"   {tool}: {count} uses")

        # Recent events timeline
        console.print("\n⏰ [bold]Recent Events Timeline:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Time", style="green", min_width=19)
        table.add_column("Type", style="yellow", min_width=12)
        table.add_column("Tool", style="red", min_width=10)
        table.add_column("Details", style="white", min_width=40)

        # Show last 10 events
        recent_events = events[:10]  # events are already reverse chronological
        for event in recent_events:
            details = ""
            if event.tool_input and isinstance(event.tool_input, dict):
                if "command" in event.tool_input:
                    details = truncate_text(event.tool_input["command"], 40)
                elif "file_path" in event.tool_input:
                    details = f"File: {truncate_text(event.tool_input['file_path'], 35)}"
            elif event.notification_message:
                details = truncate_text(event.notification_message, 40)

            table.add_row(
                format_timestamp(event.timestamp),
                event.event_type,
                event.tool_name or "",
                details,
            )

        console.print(table)

    except Exception as e:
        console.print(f"❌ Error analyzing session: {e}", style="red")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("export")
def export_events(
    output: Path = typer.Option(..., "--output", "-o", help="Output file path"),
    format_type: str = typer.Option("json", "--format", help="Export format (json or csv)"),
    event_type: str | None = typer.Option(None, "--type", help="Filter by event type"),
    session_id: str | None = typer.Option(None, "--session", help="Filter by session ID"),
    tool_name: str | None = typer.Option(None, "--tool", help="Filter by tool name"),
    limit: int = typer.Option(1000, "--limit", help="Maximum events to export"),
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Export captured events to JSON or CSV format.

    Export events matching specified criteria to a file for further analysis
    or integration with external tools.

    Args:
        output: Output file path
        format_type: Export format (json or csv)
        event_type: Filter by event type
        session_id: Filter by session ID
        tool_name: Filter by tool name
        limit: Maximum events to export
        database_url: Database connection URL

    Example:
        claude-hooks query export -o events.json --format json --type PreToolUse
        claude-hooks query export -o session_data.csv --format csv --session sess_123
    """
    if format_type not in ["json", "csv"]:
        console.print("❌ Format must be 'json' or 'csv'", style="red")
        raise typer.Exit(1)

    asyncio.run(_export_events_async(output, format_type, event_type, session_id, tool_name, limit, database_url))


async def _export_events_async(
    output: Path,
    format_type: str,
    event_type: str | None,
    session_id: str | None,
    tool_name: str | None,
    limit: int,
    database_url: str | None,
) -> None:
    """Async implementation of export command."""
    storage = AsyncStorageManager(database_url)
    try:
        await storage.initialize()

        events = await storage.get_events(
            event_type=event_type,
            session_id=session_id,
            tool_name=tool_name,
            limit=limit,
            offset=0,
        )

        if not events:
            console.print("📭 No events found matching export criteria")
            return

        # Create output directory if it doesn't exist
        output.parent.mkdir(parents=True, exist_ok=True)

        if format_type == "json":
            await _export_to_json(events, output)
        else:  # csv
            await _export_to_csv(events, output)

        console.print(f"✅ Exported {len(events)} events to {output}")

    except Exception as e:
        console.print(f"❌ Error exporting events: {e}", style="red")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


async def _export_to_json(events: list[Any], output: Path) -> None:
    """Export events to JSON format.

    Args:
        events: List of event models to export
        output: Output file path
    """
    export_data = []

    for event in events:
        event_data = {
            "event_id": event.event_id,
            "timestamp": event.timestamp,
            "event_type": event.event_type,
            "session_id": event.session_id,
            "transcript_path": event.transcript_path,
            "cwd": event.cwd,
            "hook_event_name": event.hook_event_name,
            "tool_name": event.tool_name,
            "tool_input": event.tool_input,
            "tool_response": event.tool_response,
            "notification_message": event.notification_message,
            "notification_title": event.notification_title,
            "raw_payload": event.raw_payload,
            "created_at": event.created_at.isoformat() if event.created_at else None,
        }
        export_data.append(event_data)

    with open(output, "w") as f:
        json.dump(export_data, f, indent=2, default=str)


async def _export_to_csv(events: list[Any], output: Path) -> None:
    """Export events to CSV format.

    Args:
        events: List of event models to export
        output: Output file path
    """
    if not events:
        return

    fieldnames = [
        "event_id",
        "timestamp",
        "event_type",
        "session_id",
        "transcript_path",
        "cwd",
        "hook_event_name",
        "tool_name",
        "tool_input",
        "tool_response",
        "notification_message",
        "notification_title",
        "created_at",
    ]

    with open(output, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for event in events:
            row = {
                "event_id": event.event_id,
                "timestamp": event.timestamp,
                "event_type": event.event_type,
                "session_id": event.session_id,
                "transcript_path": event.transcript_path,
                "cwd": event.cwd,
                "hook_event_name": event.hook_event_name,
                "tool_name": event.tool_name,
                "tool_input": json.dumps(event.tool_input) if event.tool_input else "",
                "tool_response": json.dumps(event.tool_response) if event.tool_response else "",
                "notification_message": event.notification_message,
                "notification_title": event.notification_title,
                "created_at": event.created_at.isoformat() if event.created_at else "",
            }
            writer.writerow(row)
