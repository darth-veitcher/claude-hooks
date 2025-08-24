# Claude Hooks Framework - Development Commands

## Project Management
```bash
# Install dependencies with UV (fast dependency management)
uv venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
uv pip install -e ".[dev]"

# Setup pre-commit hooks
pre-commit install
```

## Code Quality & Linting
```bash
# Format code
black src/ tests/
ruff --fix src/ tests/

# Type checking
mypy src/

# Run all quality checks
pre-commit run --all-files
```

## Testing
```bash
# Run all tests with coverage
pytest --cov=claude_hooks --cov-report=term-missing --cov-report=html

# Run specific test categories
pytest tests/unit/          # Unit tests
pytest tests/integration/   # Integration tests
pytest -m "not slow"        # Skip slow tests

# Test async code
pytest --asyncio-mode=auto
```

## Database Management
```bash
# Initialize database
claude-hooks setup init

# Run migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "Description"
```

## CLI Usage
```bash
# Main entry point
claude-hooks --help

# Setup and initialization
claude-hooks setup init [--db DATABASE_URL]
claude-hooks setup validate
claude-hooks setup info

# Capture events (called by Claude Code hooks)
claude-hooks capture pre-tool-use < event_data.json
claude-hooks capture post-tool-use < event_data.json

# Query events
claude-hooks query list --type PreToolUse --limit 50
claude-hooks query stats
claude-hooks query export events.json

# Monitor events
claude-hooks monitor live --refresh 1.0
```

## System Utilities (Darwin/macOS)
- `ls` - List directory contents
- `find` - Find files (prefer `rg --files` for performance)
- `grep` - Search text (prefer `rg` for performance)
- `git` - Version control operations
- `python3` / `python` - Python interpreter
