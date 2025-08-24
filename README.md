# Claude Hooks Framework

Lightweight framework for capturing Claude Code lifecycle events and analyzing AI-assisted development workflows.

## Quick Start

### Installation

Install Claude Hooks Framework globally using `uv`:

```bash
uv tool install claude-hooks
```

### Initialize in Your Project

Navigate to any project directory and initialize the complete framework:

```bash
cd your-project
claude-hooks setup init
```

This single command will:
- Create a local SQLite database (`claude_events.db`) to store captured events
- Install hooks into your Claude Code settings
- Configure event capture for key lifecycle events
- Enable automatic data collection when using Claude Code

The framework is now ready to use! ✨

### Verify Setup

Check that everything is working:

```bash
claude-hooks status
```

## Usage

### Basic Commands

- `claude-hooks setup init` - Complete initialization (database + hooks)
- `claude-hooks status` - Show framework status and statistics
- `claude-hooks query list` - List captured events
- `claude-hooks monitor live` - Real-time event monitoring

### Event Capture

Events are captured automatically when you use Claude Code:

```bash
# Use Claude Code normally - events captured automatically
claude-code "analyze this file"
```

### Query Events

View captured events:

```bash
# List recent events
claude-hooks query list --limit 10

# Filter by event type
claude-hooks query list --type PreToolUse

# Export to CSV
claude-hooks query export --format csv
```

### Monitor in Real-time

Watch events as they happen:

```bash
claude-hooks monitor live --refresh 1.0
```

## Configuration

### Initialization Options

The `claude-hooks setup init` command supports several configuration options:

#### Database Options

```bash
# PostgreSQL
claude-hooks setup init --db "postgresql://user:pass@localhost/claude_events"

# Custom SQLite location
claude-hooks setup init --db "sqlite:///path/to/custom.db"
```

#### Hook Templates

```bash
# Essential events only (recommended, default)
claude-hooks setup init --template essential

# All available events
claude-hooks setup init --template all

# Performance-optimized
claude-hooks setup init --template performance
```

#### Scope Options

```bash
# User-level hooks (applies to all projects)
claude-hooks setup init --scope user

# Project-level hooks (current project only, default)
claude-hooks setup init --scope project
```

#### Database Only

```bash
# Initialize database without installing hooks
claude-hooks setup init --no-hooks
```

#### Non-interactive Mode

```bash
# Skip all prompts (useful for scripts)
claude-hooks setup init --batch
```

## Advanced Usage

### Hook Management

For advanced hook management after initialization:

```bash
# List installed hooks
claude-hooks setup list-hooks

# Validate hook configuration
claude-hooks setup validate-hooks

# Install additional hooks (if you used --no-hooks during init)
claude-hooks setup install-hooks

# Uninstall hooks
claude-hooks setup uninstall-hooks
```

### Data Analysis

```bash
# Get detailed statistics
claude-hooks setup info

# Query with filters
claude-hooks query list --tool-name Edit --since "2024-01-01"

# Aggregate analysis
claude-hooks query stats --group-by tool_name
```

## Troubleshooting

### Installation Issues

If `uv tool install claude-hooks` fails:

1. Ensure `uv` is installed: `curl -LsSf https://astral.sh/uv/install.sh | sh`
2. Update your PATH to include `~/.local/bin`
3. Restart your terminal

### Hook Issues

If hooks aren't capturing events:

```bash
# Validate configuration
claude-hooks setup validate-hooks --fix

# Check Claude Code settings
claude-hooks setup list-hooks

# Reinstall hooks
claude-hooks setup install-hooks --force

# Or re-initialize with hooks
claude-hooks setup init --batch
```

### Database Issues

```bash
# Test database connection
claude-hooks setup test-connection

# Re-initialize database
claude-hooks setup init --force
```

## Development

### Requirements

- Python 3.11+
- Claude Code installed and configured

### Local Development

```bash
# Clone repository
git clone <repository-url>
cd claude-hooks

# Install with uv
uv tool install --editable .

# Run tests
uv run pytest
```

## License

[Add your license here]

## Support

For issues and questions:
- GitHub Issues: [repository-url]/issues
- Documentation: [docs-url]
