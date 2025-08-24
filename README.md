# Claude Hooks Framework

Lightweight framework for capturing Claude Code lifecycle events and analyzing AI-assisted development workflows.

## Quick Start

### Installation

Install Claude Hooks Framework globally using `uv`:

```bash
uv tool install claude-hooks
```

### Initialize in Your Project

Navigate to any project directory and initialize the framework:

```bash
cd your-project
claude-hooks setup init
```

This creates a local SQLite database (`claude_events.db`) to store captured events.

### Install Event Hooks

Configure Claude Code to automatically capture events:

```bash
claude-hooks setup install-hooks
```

This will:
- Install hooks into your Claude Code settings
- Configure event capture for key lifecycle events
- Enable automatic data collection when using Claude Code

### Verify Setup

Check that everything is working:

```bash
claude-hooks status
```

## Usage

### Basic Commands

- `claude-hooks setup init` - Initialize database and framework
- `claude-hooks setup install-hooks` - Install event capture hooks
- `claude-hooks status` - Show framework status and statistics
- `claude-hooks query list` - List captured events
- `claude-hooks monitor live` - Real-time event monitoring

### Event Capture

Once hooks are installed, events are captured automatically when you use Claude Code:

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

### Database Options

By default, Claude Hooks uses SQLite. For production or shared environments:

```bash
# PostgreSQL
claude-hooks setup init --db "postgresql://user:pass@localhost/claude_events"

# Custom SQLite location
claude-hooks setup init --db "sqlite:///path/to/custom.db"
```

### Hook Templates

Choose different event capture templates:

```bash
# Essential events only (recommended)
claude-hooks setup install-hooks --template essential

# All available events
claude-hooks setup install-hooks --template all

# Performance-optimized
claude-hooks setup install-hooks --template performance
```

### Scope Options

Install hooks at different scopes:

```bash
# User-level (applies to all projects)
claude-hooks setup install-hooks --scope user

# Project-level (current project only)
claude-hooks setup install-hooks --scope project
```

## Advanced Usage

### Hook Management

```bash
# List installed hooks
claude-hooks setup list-hooks

# Validate hook configuration
claude-hooks setup validate-hooks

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

### Hook Installation Issues

If hooks aren't capturing events:

```bash
# Validate configuration
claude-hooks setup validate-hooks --fix

# Check Claude Code settings
claude-hooks setup list-hooks

# Reinstall hooks
claude-hooks setup install-hooks --force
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
