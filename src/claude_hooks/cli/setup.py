"""Setup CLI for Claude Hooks Framework - Initialize, validate and manage configuration."""

import asyncio
import subprocess
from pathlib import Path

import typer
from rich.console import Console

from claude_hooks.core.storage import AsyncStorageManager

# Create the setup app
app = typer.Typer(
    name="setup",
    help="Setup and configuration management for Claude Hooks Framework",
    add_completion=False,
)

console = Console()


@app.command("init")
def init_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL (default: sqlite:///claude_events.db)"),
    force: bool = typer.Option(False, "--force", help="Force reinitialization if already exists"),
) -> None:
    """Initialize Claude Hooks Framework.

    Sets up the database and creates necessary tables for event storage.
    This command should be run once before using the framework.

    Args:
        database_url: Database URL for storage
        force: Force reinitialization if already exists

    Example:
        claude-hooks setup init
        claude-hooks setup init --db postgresql://user:pass@localhost/claude_events
        claude-hooks setup init --force
    """
    asyncio.run(_init_async(database_url, force))


async def _init_async(database_url: str | None, force: bool) -> None:
    """Async implementation of init command."""
    storage = AsyncStorageManager(database_url)
    try:
        console.print("🔧 [bold]Initializing Claude Hooks Framework[/bold]")
        console.print(f"📁 Database: {storage.database_url}")

        await storage.initialize()

        # Test the connection by getting stats
        stats = await storage.get_overall_stats()

        console.print("✅ [green]Claude Hooks initialized successfully![/green]")
        console.print(f"📊 Found {stats['total_events']} existing events")
        console.print(f"🔗 Found {stats['total_sessions']} existing sessions")

        if stats["total_events"] > 0 and not force:
            console.print("💡 Use --force to reinitialize with existing data")

    except Exception as e:
        console.print(f"❌ [red]Initialization failed: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("validate")
def validate_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL to validate"),
    check_schema: bool = typer.Option(True, "--check-schema", help="Check database schema"),
) -> None:
    """Validate Claude Hooks configuration.

    Validates database connectivity, schema integrity, and configuration
    settings to ensure the framework is properly configured.

    Args:
        database_url: Database URL to validate
        check_schema: Whether to check database schema

    Example:
        claude-hooks setup validate
        claude-hooks setup validate --db postgresql://user:pass@localhost/claude_events
    """
    asyncio.run(_validate_async(database_url, check_schema))


async def _validate_async(database_url: str | None, check_schema: bool) -> None:
    """Async implementation of validate command."""
    storage = AsyncStorageManager(database_url)
    try:
        console.print("🔍 [bold]Validating Claude Hooks Configuration[/bold]")
        console.print(f"📁 Database: {storage.database_url}")

        # Test database connection
        await storage.initialize()
        console.print("✅ Database connection successful")

        if check_schema:
            # Validate schema by attempting to get stats
            stats = await storage.get_overall_stats()
            console.print("✅ Database schema validation successful")

            # Report current state
            console.print(f"📊 Current events: {stats['total_events']:,}")
            console.print(f"🔗 Current sessions: {stats['total_sessions']:,}")

            if stats["top_tools"]:
                console.print("🛠️  Most used tools:")
                for tool, count in stats["top_tools"][:3]:
                    console.print(f"   • {tool}: {count:,} uses")

        console.print("✅ [green]Configuration is valid[/green]")

    except Exception as e:
        console.print(f"❌ [red]Configuration validation failed: {e}[/red]")
        console.print("💡 Try running 'claude-hooks setup init' first")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("test-connection")
def test_connection_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL to test"),
    timeout: int = typer.Option(30, "--timeout", help="Connection timeout in seconds"),
) -> None:
    """Test database connection.

    Tests the database connection and performs basic operations to
    ensure connectivity and proper configuration.

    Args:
        database_url: Database URL to test
        timeout: Connection timeout in seconds

    Example:
        claude-hooks setup test-connection
        claude-hooks setup test-connection --db postgresql://user:pass@localhost/claude_events
        claude-hooks setup test-connection --timeout 10
    """
    asyncio.run(_test_connection_async(database_url, timeout))


async def _test_connection_async(database_url: str | None, timeout: int) -> None:
    """Async implementation of test-connection command."""
    storage = AsyncStorageManager(database_url)
    try:
        console.print("🔌 [bold]Testing Database Connection[/bold]")
        console.print(f"📁 Database: {storage.database_url}")
        console.print(f"⏱️  Timeout: {timeout} seconds")

        # Test connection with timeout
        await asyncio.wait_for(storage.initialize(), timeout=timeout)
        console.print("✅ Connection established")

        # Test basic operations
        stats = await storage.get_overall_stats()
        console.print("✅ Basic operations working")

        # Test query performance
        import time

        start_time = time.time()
        await storage.get_events(limit=1)
        query_time = (time.time() - start_time) * 1000

        console.print("✅ [green]Database connection successful[/green]")
        console.print(f"📊 Database stats: {stats['total_events']:,} events, {stats['total_sessions']:,} sessions")
        console.print(f"⚡ Query response time: {query_time:.1f}ms")

    except TimeoutError:
        console.print(f"❌ [red]Connection timeout after {timeout} seconds[/red]")
        raise typer.Exit(1) from None
    except Exception as e:
        console.print(f"❌ [red]Database connection failed: {e}[/red]")
        console.print("💡 Check your database URL and ensure the database server is running")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


@app.command("migrate")
def migrate_command(
    revision: str | None = typer.Option(None, "--revision", help="Target revision (default: head)"),
    sql: bool = typer.Option(False, "--sql", help="Show SQL without executing"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be migrated"),
) -> None:
    """Run database migrations using Alembic.

    Applies database schema migrations to upgrade the database to the
    latest version or a specific revision.

    Args:
        revision: Target revision to migrate to (default: head)
        sql: Show SQL commands without executing
        dry_run: Show what would be migrated without applying changes

    Example:
        claude-hooks setup migrate
        claude-hooks setup migrate --revision abc123
        claude-hooks setup migrate --sql
        claude-hooks setup migrate --dry-run
    """
    console.print("🔄 [bold]Running Database Migration[/bold]")

    # Check if alembic is configured
    alembic_dir = Path("alembic")
    if not alembic_dir.exists():
        console.print("❌ [red]Alembic not configured[/red]")
        console.print("💡 Run 'alembic init alembic' to initialize migrations")
        raise typer.Exit(1)

    try:
        # Build alembic command
        cmd = ["alembic"]

        if sql:
            cmd.extend(["upgrade", revision or "head", "--sql"])
        elif dry_run:
            # Use alembic show command to display what would be migrated
            cmd.extend(["show", "head"])
        else:
            cmd.extend(["upgrade", revision or "head"])

        console.print(f"🚀 Running: {' '.join(cmd)}")

        # Run the migration
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )

        if result.returncode == 0:
            if sql:
                console.print("📋 [bold]Migration SQL:[/bold]")
                console.print(result.stdout)
            elif dry_run:
                console.print("📋 [bold]Migration Plan:[/bold]")
                console.print(result.stdout)
            else:
                console.print("✅ [green]Database migration completed successfully[/green]")
                if result.stdout.strip():
                    console.print(f"📋 Output: {result.stdout.strip()}")
        else:
            console.print("❌ [red]Migration failed[/red]")
            if result.stderr:
                console.print(f"Error: {result.stderr}")
            raise typer.Exit(1)

    except subprocess.TimeoutExpired:
        console.print("❌ [red]Migration timed out after 5 minutes[/red]")
        raise typer.Exit(1) from None
    except FileNotFoundError:
        console.print("❌ [red]Alembic not found[/red]")
        console.print("💡 Install alembic: pip install alembic")
        raise typer.Exit(1) from None
    except Exception as e:
        console.print(f"❌ [red]Migration error: {e}[/red]")
        raise typer.Exit(1) from e


@app.command("info")
def info_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL"),
) -> None:
    """Show detailed system information.

    Displays comprehensive information about the Claude Hooks Framework
    installation, database configuration, and system status.

    Args:
        database_url: Database URL to check

    Example:
        claude-hooks setup info
        claude-hooks setup info --db postgresql://user:pass@localhost/claude_events
    """
    asyncio.run(_info_async(database_url))


async def _info_async(database_url: str | None) -> None:
    """Async implementation of info command."""
    import platform
    import sys
    from importlib import metadata

    console.print("ℹ️  [bold]Claude Hooks Framework Information[/bold]")
    console.print("=" * 50)

    # System information
    console.print(f"🐍 Python: {sys.version.split()[0]}")
    console.print(f"💻 Platform: {platform.system()} {platform.release()}")

    # Package information
    try:
        version = metadata.version("claude-hooks")
        console.print(f"📦 Claude Hooks: {version}")
    except Exception:
        console.print("📦 Claude Hooks: Development version")

    # Database information
    storage = AsyncStorageManager(database_url)
    console.print(f"📁 Database: {storage.database_url}")

    try:
        await storage.initialize()
        stats = await storage.get_overall_stats()

        console.print("\n📊 [bold]Database Statistics:[/bold]")
        console.print(f"   Events: {stats['total_events']:,}")
        console.print(f"   Sessions: {stats['total_sessions']:,}")
        console.print(f"   PreToolUse Events: {stats['pre_tool_use_count']:,}")

        if stats["top_tools"]:
            console.print("\n🛠️  [bold]Top Tools:[/bold]")
            for tool, count in stats["top_tools"][:5]:
                console.print(f"   {tool}: {count:,} uses")

        console.print("\n✅ [green]Database Status: Connected[/green]")

    except Exception as e:
        console.print(f"\n❌ [red]Database Status: {e}[/red]")
    finally:
        await storage.close()

    # Configuration files
    console.print("\n📂 [bold]Configuration:[/bold]")
    config_files = [
        Path("alembic.ini"),
        Path("pyproject.toml"),
        Path(".env"),
    ]

    for config_file in config_files:
        status = "✅ Found" if config_file.exists() else "❌ Missing"
        console.print(f"   {config_file.name}: {status}")
