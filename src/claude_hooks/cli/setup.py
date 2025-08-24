"""Setup CLI for Claude Hooks Framework - Initialize, validate and manage configuration."""

import asyncio
import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.prompt import Confirm, Prompt
from rich.table import Table

from claude_hooks.core.hooks_templates import HookTemplates
from claude_hooks.core.settings import ClaudeSettingsManager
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
    no_hooks: bool = typer.Option(False, "--no-hooks", help="Skip hooks installation"),
    scope: str = typer.Option("user", "--scope", help="Installation scope for hooks (user|project)"),
    template_type: str = typer.Option("essential", "--template", help="Hook template type (essential|all|performance)"),
    matcher: str = typer.Option(".*", "--matcher", help="Regex pattern for tool matching"),
    batch: bool = typer.Option(False, "--batch", help="Batch mode (non-interactive) for hooks configuration"),
) -> None:
    """Initialize Claude Hooks Framework completely.

    Sets up the database, creates necessary tables, and installs hooks into
    Claude Code settings for automatic event capture. This is a complete
    one-step initialization that gets the framework fully functional.

    Args:
        database_url: Database URL for storage
        force: Force reinitialization if already exists
        no_hooks: Skip hooks installation (database only)
        scope: Installation scope - 'user' for ~/.claude/settings.json, 'project' for .claude/settings.json
        template_type: Hook template type - 'essential', 'all', or 'performance'
        matcher: Regex pattern to match tools/events (default: all)
        batch: Batch (non-interactive) mode for hooks configuration

    Example:
        claude-hooks setup init                    # Complete setup with essential hooks
        claude-hooks setup init --no-hooks        # Database only
        claude-hooks setup init --template all    # All available hooks
        claude-hooks setup init --scope project   # Install hooks to project settings
        claude-hooks setup init --batch           # Non-interactive mode
    """
    asyncio.run(_init_async(database_url, force, no_hooks, scope, template_type, matcher, not batch))


async def _init_async(
    database_url: str | None,
    force: bool,
    no_hooks: bool,
    scope: str,
    template_type: str,
    matcher: str,
    interactive: bool,
) -> None:
    """Async implementation of init command."""
    storage = AsyncStorageManager(database_url)

    try:
        console.print("🔧 [bold]Initializing Claude Hooks Framework[/bold]")
        console.print("=" * 50)

        # Phase 1: Database Initialization
        console.print("\n📊 [bold]Phase 1: Database Setup[/bold]")
        console.print(f"📁 Database: {storage.database_url}")

        await storage.initialize()

        # Test the connection by getting stats
        stats = await storage.get_overall_stats()

        console.print("✅ [green]Database initialized successfully![/green]")
        console.print(f"📊 Found {stats['total_events']} existing events")
        console.print(f"🔗 Found {stats['total_sessions']} existing sessions")

        if stats["total_events"] > 0 and not force:
            console.print("💡 Use --force to reinitialize with existing data")

        # Phase 2: Hooks Installation (unless skipped)
        if no_hooks:
            console.print("\n⏭️  [yellow]Skipping hooks installation (--no-hooks specified)[/yellow]")
        else:
            console.print("\n🔗 [bold]Phase 2: Hooks Installation[/bold]")

            # Initialize hooks components
            settings_manager = ClaudeSettingsManager()
            hook_templates = HookTemplates(database_url)

            # Interactive configuration for hooks
            final_scope = scope
            final_template = template_type
            final_matcher = matcher

            if interactive:
                console.print("\n📋 [bold]Hooks Configuration[/bold]")

                # Confirm scope
                if final_scope == "user":
                    console.print(f"📁 Target: {settings_manager.user_settings_path}")
                else:
                    console.print(f"📁 Target: {settings_manager.project_settings_path}")

                if not Confirm.ask(f"Install hooks to {final_scope} settings?", default=True):
                    console.print("⏭️  Skipping hooks installation")
                    _display_completion_summary(storage.database_url, hooks_installed=False)
                    return

                # Select template type
                template_choice = Prompt.ask(
                    "Select hook template", choices=["essential", "all", "performance"], default=final_template
                )
                final_template = template_choice

                # Confirm database URL
                display_db_url = database_url or hook_templates.database_url
                console.print(f"🗄️  Database: {display_db_url}")
                if not Confirm.ask("Use this database URL for hooks?", default=True):
                    new_db_url = Prompt.ask("Enter database URL")
                    hook_templates = HookTemplates(new_db_url)

                # Show matcher pattern
                console.print(f"🎯 Matcher pattern: {final_matcher}")
                if not Confirm.ask("Use this matcher pattern?", default=True):
                    final_matcher = Prompt.ask("Enter matcher pattern", default=final_matcher)

            # Check for existing hooks
            existing_hooks = settings_manager.list_installed_hooks()
            if existing_hooks["claude_hooks_count"] > 0 and not force:
                console.print(f"⚠️  Found {existing_hooks['claude_hooks_count']} existing Claude Hooks")
                if interactive:
                    if not Confirm.ask("Continue and merge with existing hooks?", default=True):
                        console.print("⏭️  Skipping hooks installation")
                        _display_completion_summary(storage.database_url, hooks_installed=False)
                        return
                else:
                    console.print("💡 Use --force to overwrite existing hooks")

            # Generate hooks based on template type
            if final_template == "essential":
                hooks_config = hook_templates.get_essential_hooks(final_matcher)
            elif final_template == "all":
                hooks_config = hook_templates.get_all_standard_hooks(final_matcher)
            elif final_template == "performance":
                hooks_config = hook_templates.get_performance_optimized_hooks()
            else:
                console.print(f"❌ Unknown template type: {final_template}")
                raise typer.Exit(1)

            # Validate hooks configuration
            validation = hook_templates.validate_hook_configuration(hooks_config)
            if validation["errors"]:
                console.print("❌ [red]Hook configuration validation failed:[/red]")
                for error in validation["errors"]:
                    console.print(f"   • {error}")
                raise typer.Exit(1)

            if validation["warnings"] and interactive:
                console.print("⚠️  [yellow]Warnings found:[/yellow]")
                for warning in validation["warnings"]:
                    console.print(f"   • {warning}")
                if not Confirm.ask("Continue with installation?", default=True):
                    console.print("⏭️  Hooks installation cancelled")
                    _display_completion_summary(storage.database_url, hooks_installed=False)
                    return

            # Install hooks
            console.print(f"\n🚀 Installing {len(hooks_config)} hook types...")

            if final_scope == "user":
                backup_path = settings_manager.add_hooks_to_user_settings(hooks_config, merge=not force)
            else:
                backup_path = settings_manager.add_hooks_to_project_settings(hooks_config, merge=not force)

            console.print("✅ [green]Hooks installed successfully![/green]")
            console.print(f"📁 Target: {final_scope} settings")
            console.print(f"🔗 Events: {', '.join(hooks_config.keys())}")

            if backup_path:
                console.print(f"💾 Backup: {backup_path}")

            # Validate final configuration
            validation_result = settings_manager.validate_settings()
            if validation_result["valid"]:
                console.print(f"✅ Configuration validated: {validation_result['hooks_count']} total hooks")
            else:
                console.print("⚠️  [yellow]Configuration validation found issues[/yellow]")

            _display_completion_summary(storage.database_url, hooks_installed=True, template=final_template)

    except Exception as e:
        console.print(f"❌ [red]Initialization failed: {e}[/red]")
        raise typer.Exit(1) from e
    finally:
        await storage.close()


def _display_completion_summary(database_url: str, hooks_installed: bool, template: str | None = None) -> None:
    """Display completion summary and next steps."""
    console.print("\n" + "=" * 50)
    console.print("🎉 [bold green]Claude Hooks Framework Ready![/bold green]")
    console.print("=" * 50)

    console.print(f"\n📊 Database: {database_url}")

    if hooks_installed:
        console.print(f"🔗 Hooks: Installed ({template} template)")
        console.print("\n✨ [bold]Framework is fully functional![/bold]")
        console.print("\n💡 [bold]Next steps:[/bold]")
        console.print("   • Start using Claude Code - events will be captured automatically")
        console.print("   • View events: claude-hooks events list")
        console.print("   • Check status: claude-hooks setup validate")
        console.print("   • List hooks: claude-hooks setup list-hooks")
    else:
        console.print("🔗 Hooks: Not installed")
        console.print("\n⚠️  [yellow]Database ready, but hooks not installed[/yellow]")
        console.print("\n💡 [bold]To complete setup:[/bold]")
        console.print("   • Install hooks: claude-hooks setup install-hooks")
        console.print("   • Or run: claude-hooks setup init --force (to include hooks)")

    console.print("\n📚 [bold]Documentation:[/bold]")
    console.print("   • Query events: claude-hooks query --help")
    console.print("   • Analytics: claude-hooks analytics --help")
    console.print("   • Settings: claude-hooks setup --help")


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


# Hooks Management Commands


@app.command("install-hooks")
def install_hooks_command(
    database_url: str | None = typer.Option(None, "--db", help="Database URL for hooks"),
    scope: str = typer.Option("user", "--scope", help="Installation scope (user|project)"),
    events: list[str] | None = typer.Option(None, "--events", help="Specific events to install hooks for"),
    matcher: str = typer.Option(".*", "--matcher", help="Regex pattern for tool matching"),
    template_type: str = typer.Option("essential", "--template", help="Template type (essential|all|performance)"),
    force: bool = typer.Option(False, "--force", help="Force installation, overwriting existing hooks"),
    interactive: bool = typer.Option(True, "--interactive/--batch", help="Interactive mode for configuration"),
) -> None:
    """Install Claude Hooks Framework hooks into Claude Code settings.

    Sets up event hooks in .claude/settings.json to automatically capture
    Claude Code lifecycle events. Supports both interactive and batch modes.

    Args:
        database_url: Database URL for event storage
        scope: Installation scope - 'user' for ~/.claude/settings.json, 'project' for .claude/settings.json
        events: Specific events to install hooks for (default: template-dependent)
        matcher: Regex pattern to match tools/events (default: all)
        template_type: Hook template type - 'essential', 'all', or 'performance'
        force: Force installation, overwriting existing hooks
        interactive: Enable interactive configuration mode

    Example:
        claude-hooks setup install-hooks
        claude-hooks setup install-hooks --scope project --template all
        claude-hooks setup install-hooks --events PreToolUse PostToolUse --batch
        claude-hooks setup install-hooks --db "postgresql://user:pass@localhost/events"
    """
    try:
        console.print("🔧 [bold]Installing Claude Hooks Framework Hooks[/bold]")

        # Initialize components
        settings_manager = ClaudeSettingsManager()
        hook_templates = HookTemplates(database_url)

        # Interactive configuration
        if interactive:
            console.print("\n📋 [bold]Hook Installation Configuration[/bold]")

            # Confirm scope
            if scope == "user":
                console.print(f"📁 Target: {settings_manager.user_settings_path}")
            else:
                console.print(f"📁 Target: {settings_manager.project_settings_path}")

            if not Confirm.ask(f"Install hooks to {scope} settings?", default=True):
                console.print("❌ Installation cancelled")
                raise typer.Exit(0)

            # Select template type if not specified
            if not events:
                template_choice = Prompt.ask(
                    "Select hook template", choices=["essential", "all", "performance"], default=template_type
                )
                template_type = template_choice

            # Confirm database URL
            display_db_url = database_url or hook_templates.database_url
            console.print(f"🗄️  Database: {display_db_url}")
            if not Confirm.ask("Use this database URL?", default=True):
                database_url = Prompt.ask("Enter database URL")
                hook_templates = HookTemplates(database_url)

            # Show matcher pattern
            console.print(f"🎯 Matcher pattern: {matcher}")
            if not Confirm.ask("Use this matcher pattern?", default=True):
                matcher = Prompt.ask("Enter matcher pattern", default=matcher)

        # Check for existing hooks
        existing_hooks = settings_manager.list_installed_hooks()
        if existing_hooks["claude_hooks_count"] > 0 and not force:
            console.print(f"⚠️  Found {existing_hooks['claude_hooks_count']} existing Claude Hooks")
            if interactive:
                if not Confirm.ask("Continue and merge with existing hooks?", default=True):
                    console.print("❌ Installation cancelled")
                    raise typer.Exit(0)
            else:
                console.print("💡 Use --force to overwrite existing hooks")
                raise typer.Exit(1)

        # Generate hooks based on template type and events
        if events:
            hooks_config = hook_templates.get_all_standard_hooks(matcher, events)
        elif template_type == "essential":
            hooks_config = hook_templates.get_essential_hooks(matcher)
        elif template_type == "all":
            hooks_config = hook_templates.get_all_standard_hooks(matcher)
        elif template_type == "performance":
            hooks_config = hook_templates.get_performance_optimized_hooks()
        else:
            console.print(f"❌ Unknown template type: {template_type}")
            raise typer.Exit(1)

        # Validate hooks configuration
        validation = hook_templates.validate_hook_configuration(hooks_config)
        if validation["errors"]:
            console.print("❌ [red]Hook configuration validation failed:[/red]")
            for error in validation["errors"]:
                console.print(f"   • {error}")
            raise typer.Exit(1)

        if validation["warnings"] and interactive:
            console.print("⚠️  [yellow]Warnings found:[/yellow]")
            for warning in validation["warnings"]:
                console.print(f"   • {warning}")
            if not Confirm.ask("Continue with installation?", default=True):
                console.print("❌ Installation cancelled")
                raise typer.Exit(0)

        # Install hooks
        console.print(f"\n🚀 Installing {len(hooks_config)} hook types...")

        if scope == "user":
            backup_path = settings_manager.add_hooks_to_user_settings(hooks_config, merge=not force)
        else:
            backup_path = settings_manager.add_hooks_to_project_settings(hooks_config, merge=not force)

        # Display installation summary
        console.print("✅ [green]Hooks installed successfully![/green]")
        console.print(f"📁 Target: {scope} settings")
        console.print(f"🔗 Events configured: {', '.join(hooks_config.keys())}")
        console.print(f"🗄️  Database: {hook_templates.database_url}")

        if backup_path:
            console.print(f"💾 Backup created: {backup_path}")

        # Validation check
        validation_result = settings_manager.validate_settings()
        if validation_result["valid"]:
            console.print(f"✅ Configuration validated: {validation_result['hooks_count']} total hooks")
        else:
            console.print("⚠️  [yellow]Configuration validation found issues[/yellow]")

        console.print("\n💡 [bold]Next steps:[/bold]")
        console.print("   • Test hooks: claude-hooks setup validate-hooks")
        console.print("   • View installed hooks: claude-hooks setup list-hooks")
        console.print("   • Start using Claude Code to capture events automatically")

    except Exception as e:
        console.print(f"❌ [red]Hook installation failed: {e}[/red]")
        raise typer.Exit(1) from e


@app.command("uninstall-hooks")
def uninstall_hooks_command(
    scope: str = typer.Option("user", "--scope", help="Uninstallation scope (user|project|both)"),
    backup_restore: bool = typer.Option(False, "--restore-backup", help="Restore from most recent backup"),
    interactive: bool = typer.Option(True, "--interactive/--batch", help="Interactive confirmation mode"),
) -> None:
    """Uninstall Claude Hooks Framework hooks from Claude Code settings.

    Safely removes all Claude Hooks Framework hooks from settings.json files
    while preserving other hooks and settings. Supports backup restoration.

    Args:
        scope: Uninstallation scope - 'user', 'project', or 'both'
        backup_restore: Restore settings from most recent backup instead of selective removal
        interactive: Enable interactive confirmation mode

    Example:
        claude-hooks setup uninstall-hooks
        claude-hooks setup uninstall-hooks --scope both
        claude-hooks setup uninstall-hooks --restore-backup
    """
    try:
        console.print("🗑️  [bold]Uninstalling Claude Hooks Framework Hooks[/bold]")

        settings_manager = ClaudeSettingsManager()

        # Check current hooks
        existing_hooks = settings_manager.list_installed_hooks()
        if existing_hooks["claude_hooks_count"] == 0:
            console.print("ℹ️  No Claude Hooks Framework hooks found to uninstall")
            return

        console.print(f"📊 Found {existing_hooks['claude_hooks_count']} Claude Hooks Framework hooks")

        if interactive:
            # Show hook summary
            table = Table(title="Current Claude Hooks Framework Hooks")
            table.add_column("Scope")
            table.add_column("Event Type")
            table.add_column("Matcher")
            table.add_column("Command")

            for event_type, hooks in existing_hooks["user_hooks"].items():
                for hook in hooks:
                    if hook["is_claude_hooks"]:
                        table.add_row("User", event_type, hook["matcher"], hook["command"][:50] + "...")

            for event_type, hooks in existing_hooks["project_hooks"].items():
                for hook in hooks:
                    if hook["is_claude_hooks"]:
                        table.add_row("Project", event_type, hook["matcher"], hook["command"][:50] + "...")

            if table.rows:
                console.print(table)

            # Confirm uninstallation
            if not Confirm.ask("Uninstall all Claude Hooks Framework hooks?", default=False):
                console.print("❌ Uninstallation cancelled")
                raise typer.Exit(0)

        removed_count = 0

        # Handle backup restoration
        if backup_restore:
            console.print("🔄 Restoring from backup files...")

            # Find and restore backups
            backup_files = []
            if scope in ("user", "both"):
                user_backup = settings_manager.user_settings_path.with_suffix(".json.backup")
                if user_backup.exists():
                    backup_files.append(("user", user_backup))

            if scope in ("project", "both"):
                project_backup = settings_manager.project_settings_path.with_suffix(".json.backup")
                if project_backup.exists():
                    backup_files.append(("project", project_backup))

            if not backup_files:
                console.print("❌ No backup files found")
                raise typer.Exit(1)

            for backup_scope, backup_file in backup_files:
                try:
                    if backup_scope == "user":
                        settings_manager._restore_backup(settings_manager.user_settings_path, backup_file)
                    else:
                        settings_manager._restore_backup(settings_manager.project_settings_path, backup_file)
                    console.print(f"✅ Restored {backup_scope} settings from backup")
                    removed_count += 1
                except Exception as e:
                    console.print(f"❌ Failed to restore {backup_scope} backup: {e}")

        else:
            # Selective removal
            if scope in ("user", "both"):
                backup_path = settings_manager.remove_claude_hooks("user")
                if backup_path:
                    console.print("✅ Removed Claude Hooks from user settings")
                    console.print(f"💾 Backup created: {backup_path}")
                    removed_count += 1

            if scope in ("project", "both"):
                backup_path = settings_manager.remove_claude_hooks("project")
                if backup_path:
                    console.print("✅ Removed Claude Hooks from project settings")
                    console.print(f"💾 Backup created: {backup_path}")
                    removed_count += 1

        if removed_count > 0:
            console.print("✅ [green]Hooks uninstalled successfully![/green]")

            # Validate remaining configuration
            validation_result = settings_manager.validate_settings()
            if validation_result["valid"]:
                console.print("✅ Remaining configuration is valid")
            else:
                console.print("⚠️  [yellow]Configuration validation found issues[/yellow]")
                for error in validation_result["errors"]:
                    console.print(f"   • {error}")
        else:
            console.print("ℹ️  No hooks were uninstalled")

    except Exception as e:
        console.print(f"❌ [red]Hook uninstallation failed: {e}[/red]")
        raise typer.Exit(1) from e


@app.command("validate-hooks")
def validate_hooks_command(
    scope: str = typer.Option("merged", "--scope", help="Validation scope (user|project|merged)"),
    check_commands: bool = typer.Option(True, "--check-commands", help="Test hook commands for executability"),
    fix_issues: bool = typer.Option(False, "--fix", help="Attempt to fix common issues automatically"),
) -> None:
    """Validate Claude Hooks Framework hook configurations.

    Validates hook configurations in Claude Code settings for syntax errors,
    regex patterns, command executability, and performance issues.

    Args:
        scope: Validation scope - 'user', 'project', or 'merged'
        check_commands: Test that hook commands are executable
        fix_issues: Attempt to automatically fix common issues

    Example:
        claude-hooks setup validate-hooks
        claude-hooks setup validate-hooks --scope user
        claude-hooks setup validate-hooks --check-commands --fix
    """
    try:
        console.print("🔍 [bold]Validating Claude Hooks Framework Hooks[/bold]")

        settings_manager = ClaudeSettingsManager()

        # Read settings based on scope
        if scope == "user":
            settings = settings_manager.read_user_settings()
            console.print(f"📁 Validating: {settings_manager.user_settings_path}")
        elif scope == "project":
            settings = settings_manager.read_project_settings()
            console.print(f"📁 Validating: {settings_manager.project_settings_path}")
        else:  # merged
            settings = settings_manager.read_merged_settings()
            console.print("📁 Validating: Merged user and project settings")

        if not settings or not settings.hooks:
            console.print("ℹ️  No hooks found to validate")
            return

        # Basic validation
        validation_result = settings_manager.validate_settings()

        # Template-based validation
        hook_templates = HookTemplates()
        hooks_dict = {event: [matcher.__dict__ for matcher in matchers] for event, matchers in settings.hooks.items()}
        template_validation = hook_templates.validate_hook_configuration(hooks_dict)

        # Combine results
        all_errors = validation_result["errors"] + template_validation["errors"]
        all_warnings = validation_result["warnings"] + template_validation["warnings"]

        # Display results
        console.print("\n📊 [bold]Validation Results:[/bold]")
        console.print(f"   Total hooks: {validation_result['hooks_count']}")
        console.print(f"   Events configured: {len(validation_result['events_configured'])}")
        console.print(f"   Errors: {len(all_errors)}")
        console.print(f"   Warnings: {len(all_warnings)}")

        if all_errors:
            console.print("\n❌ [red]Errors found:[/red]")
            for error in all_errors:
                console.print(f"   • {error}")

        if all_warnings:
            console.print("\n⚠️  [yellow]Warnings:[/yellow]")
            for warning in all_warnings:
                console.print(f"   • {warning}")

        # Command executability check
        if check_commands:
            console.print("\n🧪 [bold]Testing command executability...[/bold]")

            claude_hooks_found = False
            for _event_type, matchers in settings.hooks.items():
                for matcher in matchers:
                    for hook in matcher.hooks:
                        if "claude-hooks" in hook.command:
                            claude_hooks_found = True
                            # Test basic claude-hooks command
                            try:
                                result = subprocess.run(
                                    ["claude-hooks", "--version"], capture_output=True, text=True, timeout=10
                                )
                                if result.returncode == 0:
                                    console.print("✅ claude-hooks command is executable")
                                else:
                                    console.print("❌ claude-hooks command failed")
                                    all_errors.append("claude-hooks command is not working properly")
                            except FileNotFoundError:
                                console.print("❌ claude-hooks command not found in PATH")
                                all_errors.append("claude-hooks command not found in PATH")
                            except Exception as e:
                                console.print(f"❌ Error testing claude-hooks command: {e}")
                                all_errors.append(f"Error testing claude-hooks command: {e}")
                            break
                    if claude_hooks_found:
                        break
                if claude_hooks_found:
                    break

        # Auto-fix common issues
        if fix_issues and all_errors:
            console.print("\n🔧 [bold]Attempting to fix issues...[/bold]")
            fixes_applied = 0

            # Example fix: Update database URL format
            for event_type, matchers in settings.hooks.items():
                for matcher in matchers:
                    for hook in matcher.hooks:
                        if (
                            "claude-hooks" in hook.command
                            and "sqlite:///" in hook.command
                            and "sqlite+aiosqlite:///" not in hook.command
                        ):
                            hook.command = hook.command.replace("sqlite:///", "sqlite+aiosqlite:///")
                            console.print(f"🔧 Fixed database URL format in {event_type}")
                            fixes_applied += 1

            if fixes_applied > 0:
                # Write back fixed settings
                if scope == "user":
                    settings_manager.write_user_settings(settings)
                elif scope == "project":
                    settings_manager.write_project_settings(settings)

                console.print(f"✅ Applied {fixes_applied} fixes")
            else:
                console.print("ℹ️  No fixable issues found")

        # Final status
        if all_errors:
            console.print("\n❌ [red]Validation failed[/red]")
            console.print("💡 Run with --fix to attempt automatic repairs")
            raise typer.Exit(1)
        elif all_warnings:
            console.print("\n⚠️  [yellow]Validation passed with warnings[/yellow]")
        else:
            console.print("\n✅ [green]All hooks validated successfully![/green]")

    except Exception as e:
        console.print(f"❌ [red]Hook validation failed: {e}[/red]")
        raise typer.Exit(1) from e


@app.command("list-hooks")
def list_hooks_command(
    scope: str = typer.Option("all", "--scope", help="Display scope (user|project|all)"),
    format_type: str = typer.Option("table", "--format", help="Output format (table|json|text)"),
    claude_hooks_only: bool = typer.Option(False, "--claude-hooks-only", help="Show only Claude Hooks Framework hooks"),
) -> None:
    """List currently installed hooks in Claude Code settings.

    Displays all hooks configured in Claude Code settings.json files with
    detailed information about matchers, commands, and configuration.

    Args:
        scope: Display scope - 'user', 'project', or 'all'
        format_type: Output format - 'table', 'json', or 'text'
        claude_hooks_only: Filter to show only Claude Hooks Framework hooks

    Example:
        claude-hooks setup list-hooks
        claude-hooks setup list-hooks --scope user --format json
        claude-hooks setup list-hooks --claude-hooks-only
    """
    try:
        console.print("📋 [bold]Installed Claude Code Hooks[/bold]")

        settings_manager = ClaudeSettingsManager()
        hooks_info = settings_manager.list_installed_hooks()

        if format_type == "json":
            import json

            console.print(json.dumps(hooks_info, indent=2))
            return

        # Summary
        console.print("\n📊 [bold]Summary:[/bold]")
        console.print(f"   Total hooks: {hooks_info['total_hooks']}")
        console.print(f"   Claude Hooks Framework: {hooks_info['claude_hooks_count']}")
        console.print(f"   Other hooks: {hooks_info['total_hooks'] - hooks_info['claude_hooks_count']}")

        if hooks_info["total_hooks"] == 0:
            console.print("\nℹ️  No hooks installed")
            console.print("💡 Run 'claude-hooks setup install-hooks' to install hooks")
            return

        # Display user hooks
        if scope in ("user", "all") and hooks_info["user_hooks"]:
            console.print(f"\n👤 [bold]User Hooks ({settings_manager.user_settings_path}):[/bold]")

            if format_type == "table":
                table = Table()
                table.add_column("Event Type")
                table.add_column("Matcher")
                table.add_column("Command")
                table.add_column("Type")
                table.add_column("Claude Hooks")

                for event_type, hooks in hooks_info["user_hooks"].items():
                    for hook in hooks:
                        if not claude_hooks_only or hook["is_claude_hooks"]:
                            table.add_row(
                                event_type,
                                hook["matcher"],
                                hook["command"][:60] + "..." if len(hook["command"]) > 60 else hook["command"],
                                hook["type"],
                                "✅" if hook["is_claude_hooks"] else "❌",
                            )

                if table.rows:
                    console.print(table)
                else:
                    console.print("   No matching hooks found")

            else:  # text format
                for event_type, hooks in hooks_info["user_hooks"].items():
                    console.print(f"   📝 {event_type}:")
                    for hook in hooks:
                        if not claude_hooks_only or hook["is_claude_hooks"]:
                            console.print(f"      • {hook['matcher']} → {hook['command']}")

        # Display project hooks
        if scope in ("project", "all") and hooks_info["project_hooks"]:
            console.print(f"\n📁 [bold]Project Hooks ({settings_manager.project_settings_path}):[/bold]")

            if format_type == "table":
                table = Table()
                table.add_column("Event Type")
                table.add_column("Matcher")
                table.add_column("Command")
                table.add_column("Type")
                table.add_column("Claude Hooks")

                for event_type, hooks in hooks_info["project_hooks"].items():
                    for hook in hooks:
                        if not claude_hooks_only or hook["is_claude_hooks"]:
                            table.add_row(
                                event_type,
                                hook["matcher"],
                                hook["command"][:60] + "..." if len(hook["command"]) > 60 else hook["command"],
                                hook["type"],
                                "✅" if hook["is_claude_hooks"] else "❌",
                            )

                if table.rows:
                    console.print(table)
                else:
                    console.print("   No matching hooks found")

            else:  # text format
                for event_type, hooks in hooks_info["project_hooks"].items():
                    console.print(f"   📝 {event_type}:")
                    for hook in hooks:
                        if not claude_hooks_only or hook["is_claude_hooks"]:
                            console.print(f"      • {hook['matcher']} → {hook['command']}")

        if not hooks_info["user_hooks"] and not hooks_info["project_hooks"]:
            console.print("\nℹ️  No hooks found in specified scope")

        # Recommendations
        if hooks_info["claude_hooks_count"] == 0:
            console.print("\n💡 [bold]Recommendations:[/bold]")
            console.print("   • Install hooks: claude-hooks setup install-hooks")
            console.print("   • Start with essential events for better performance")

        elif hooks_info["claude_hooks_count"] < 4:
            console.print("\n💡 [bold]Recommendations:[/bold]")
            console.print("   • Consider installing more events for comprehensive monitoring")
            console.print("   • Use 'claude-hooks setup install-hooks --template all' for full coverage")

    except Exception as e:
        console.print(f"❌ [red]Failed to list hooks: {e}[/red]")
        raise typer.Exit(1) from e
