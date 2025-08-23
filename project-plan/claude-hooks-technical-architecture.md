# Claude Hooks Framework: Lightweight Event Capture & Storage

## Correct Architecture Understanding

After reviewing the Claude Code hooks documentation, the framework works as follows:

1. **`.claude/settings.json`** configures hooks that point to our CLI commands
2. **Claude Code calls our CLI** when lifecycle events occur (PreToolUse, PostToolUse, etc.)
3. **Claude passes event data via stdin as JSON** to our commands
4. **Our CLI captures and stores** this data in SQLite
5. **Separate tools query and analyze** the stored data

## Framework Design

### Updated Project Structure with Async SQLAlchemy

```
claude-hooks-framework/
├── src/
│   └── claude_hooks/
│       ├── __init__.py
│       ├── py.typed
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py          # Main Typer app
│       │   ├── capture.py       # Event capture commands (called by Claude)
│       │   ├── query.py         # Query and analysis commands  
│       │   ├── setup.py         # Configuration setup
│       │   └── monitor.py       # Real-time monitoring
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py        # SQLAlchemy models
│       │   ├── events.py        # Pydantic event models
│       │   ├── storage.py       # Async SQLAlchemy storage manager
│       │   └── config.py        # Configuration management
│       └── utils/
│           ├── __init__.py
│           ├── logging.py       # Structured logging
│           └── json_utils.py    # JSON parsing utilities
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_storage.py      # Async storage tests
│   │   ├── test_events.py       # Event model tests
│   │   └── test_capture.py      # CLI capture tests
│   ├── integration/
│   │   ├── test_postgres.py     # PostgreSQL integration tests
│   │   └── test_migration.py    # Database migration tests
│   └── fixtures/
├── docs/
└── pyproject.toml
```

### pyproject.toml with Async SQLAlchemy Dependencies

```toml
[build-system]
requires = ["hatchling", "hatch-vcs"]
build-backend = "hatchling.build"

[project]
name = "claude-hooks-framework"
dynamic = ["version"]
description = "Lightweight framework for capturing and storing Claude Code lifecycle events"
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"
keywords = ["claude", "hooks", "events", "monitoring", "observability"]
authors = [
  { name = "Your Name", email = "your.email@example.com" },
]
classifiers = [
  "Development Status :: 4 - Beta",
  "Programming Language :: Python",
  "Programming Language :: Python :: 3.11",
  "Programming Language :: Python :: 3.12",
  "Programming Language :: Python :: Implementation :: CPython",
  "Programming Language :: Python :: Implementation :: PyPy",
  "Topic :: Software Development :: Libraries :: Python Modules",
  "Topic :: System :: Monitoring",
  "Intended Audience :: Developers",
  "License :: OSI Approved :: MIT License",
]

dependencies = [
  # Core async framework
  "pydantic>=2.0.0",
  "typer[all]>=0.9.0",
  
  # Async SQLAlchemy stack
  "sqlalchemy[asyncio]>=2.0.0",
  "aiosqlite>=0.19.0",           # SQLite async driver
  "asyncpg>=0.28.0",             # PostgreSQL async driver (optional)
  
  # CLI and display
  "rich>=13.0.0",
  "structlog>=23.0.0",
  
  # Data processing
  "pandas>=2.0.0",               # For export functionality
]

[project.optional-dependencies]
# PostgreSQL support (optional)
postgres = [
  "asyncpg>=0.28.0",
]

# Development dependencies
dev = [
  "pytest>=7.0.0",
  "pytest-asyncio>=0.21.0",
  "pytest-cov>=4.0.0",
  "pytest-mock>=3.10.0",
  "black>=23.0.0",
  "ruff>=0.1.0",
  "mypy>=1.5.0",
  "pre-commit>=3.0.0",
]

# Documentation dependencies
docs = [
  "mkdocs>=1.5.0",
  "mkdocstrings[python]>=0.22.0",
  "mkdocs-material>=9.0.0",
  "mike>=1.1.0",
]

# Testing with nox
test = [
  "nox>=2023.4.22",
  "coverage[toml]>=7.0.0",
]

[project.urls]
Documentation = "https://claude-hooks-framework.readthedocs.io/"
Issues = "https://github.com/username/claude-hooks-framework/issues"
Source = "https://github.com/username/claude-hooks-framework"

[project.scripts]
claude-hooks = "claude_hooks.cli.main:app"

[tool.hatch.version]
source = "vcs"

[tool.hatch.envs.default]
dependencies = [
  "coverage[toml]>=6.5",
  "pytest",
  "pytest-asyncio",
]
[tool.hatch.envs.default.scripts]
test = "pytest {args:tests}"
test-cov = "coverage run -m pytest {args:tests}"
cov-report = [
  "- coverage combine",
  "coverage report",
]
cov-html = [
  "- coverage combine", 
  "coverage html",
]

[[tool.hatch.envs.all.matrix]]
python = ["3.11", "3.12"]

[tool.hatch.envs.lint]
detached = true
dependencies = [
  "black>=23.1.0",
  "mypy>=1.0.0",
  "ruff>=0.0.243",
]
[tool.hatch.envs.lint.scripts]
typing = "mypy --install-types --non-interactive {args:src/claude_hooks tests}"
style = [
  "ruff {args:.}",
  "black --check --diff {args:.}",
]
fmt = [
  "black {args:.}",
  "ruff --fix {args:.}",
  "style",
]
all = [
  "style",
  "typing",
]

[tool.black]
target-version = ["py311"]
line-length = 120
skip-string-normalization = true

[tool.ruff]
target-version = "py311"
line-length = 120
select = [
  "A",
  "ARG", 
  "B",
  "C",
  "DTZ",
  "E",
  "EM",
  "F",
  "FBT",
  "I",
  "ICN",
  "ISC",
  "N",
  "PLC",
  "PLE",
  "PLR",
  "PLW",
  "Q",
  "RUF",
  "S",
  "T",
  "TID",
  "UP",
  "W",
  "YTT",
]
ignore = [
  # Allow non-abstract empty methods in abstract base classes
  "B027",
  # Allow boolean positional values in function calls, like `dict.get(... True)`
  "FBT003",
  # Ignore checks for possible passwords
  "S105", "S106", "S107",
  # Ignore complexity
  "C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915",
]
unfixable = [
  # Don't touch unused imports
  "F401",
]

[tool.ruff.isort]
known-first-party = ["claude_hooks"]

[tool.ruff.flake8-tidy-imports]
ban-relative-imports = "all"

[tool.ruff.per-file-ignores]
# Tests can use magic values, assertions, and relative imports
"tests/**/*" = ["PLR2004", "S101", "TID252"]

[tool.coverage.run]
source_pkgs = ["claude_hooks", "tests"]
branch = true
parallel = true
omit = [
  "src/claude_hooks/__about__.py",
]

[tool.coverage.paths]
claude_hooks = ["src/claude_hooks", "*/claude-hooks-framework/src/claude_hooks"]
tests = ["tests", "*/claude-hooks-framework/tests"]

[tool.coverage.report]
exclude_lines = [
  "no cov",
  "if __name__ == .__main__.:",
  "if TYPE_CHECKING:",
]

[tool.mypy]
python_version = "3.11"
strict = true
warn_unreachable = true
pretty = true
show_column_numbers = true
show_error_codes = true
show_error_context = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false

[[tool.mypy.overrides]]
module = [
  "pandas.*",
  "rich.*",
  "typer.*",
]
ignore_missing_imports = true

[tool.pytest.ini_options]
minversion = "6.0"
addopts = [
  "--strict-markers",
  "--strict-config",
  "-ra",
]
testpaths = ["tests"]
asyncio_mode = "auto"
markers = [
  "slow: marks tests as slow (deselect with '-m \"not slow\"')",
  "postgres: marks tests as requiring PostgreSQL",
]
```

### Database Schema

```sql
-- Main events table optimized for time-series queries
CREATE TABLE claude_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT UNIQUE NOT NULL,
    timestamp REAL NOT NULL,
    event_type TEXT NOT NULL,
    session_id TEXT NOT NULL,
    
    -- Common fields
    transcript_path TEXT,
    cwd TEXT,
    hook_event_name TEXT,
    
    -- Tool-specific fields (for PreToolUse/PostToolUse)
    tool_name TEXT,
    tool_input JSON,
    tool_response JSON,
    
    -- Other event-specific data
    notification_message TEXT,
    notification_title TEXT,
    stop_hook_active BOOLEAN,
    
    -- Metadata
    raw_payload JSON NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Optimized indexes for common queries
CREATE INDEX idx_events_timestamp ON claude_events(timestamp);
CREATE INDEX idx_events_type_session ON claude_events(event_type, session_id);
CREATE INDEX idx_events_tool_name ON claude_events(tool_name) WHERE tool_name IS NOT NULL;
CREATE INDEX idx_events_session_time ON claude_events(session_id, timestamp);

-- Session tracking
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    first_event_time REAL,
    last_event_time REAL,
    event_count INTEGER DEFAULT 0,
    project_path TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Pydantic Event Models

```python
# src/claude_hooks/core/events.py
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal, Union
from datetime import datetime
import time

class BaseEventPayload(BaseModel):
    """Base payload for all Claude events."""
    session_id: str
    transcript_path: str
    cwd: str = Field(alias="cwd", default="")
    hook_event_name: str

class PreToolUsePayload(BaseEventPayload):
    """PreToolUse event payload."""
    tool_name: str
    tool_input: Dict[str, Any]

class PostToolUsePayload(PreToolUsePayload):
    """PostToolUse event payload with response."""
    tool_response: Dict[str, Any]

class NotificationPayload(BaseEventPayload):
    """Notification event payload."""
    message: str
    title: str = "Claude Code"

class StopPayload(BaseEventPayload):
    """Stop event payload."""
    stop_hook_active: bool = False

class SubagentStopPayload(BaseEventPayload):
    """SubagentStop event payload."""
    pass

class PreCompactPayload(BaseEventPayload):
    """PreCompact event payload."""
    pass

class SessionStartPayload(BaseEventPayload):
    """SessionStart event payload."""
    source: Literal["startup", "resume", "clear"]

class SessionEndPayload(BaseEventPayload):
    """SessionEnd event payload."""
    pass

class UserPromptSubmitPayload(BaseEventPayload):
    """UserPromptSubmit event payload."""
    pass

EventPayload = Union[
    PreToolUsePayload,
    PostToolUsePayload,
    NotificationPayload,
    StopPayload,
    SubagentStopPayload,
    PreCompactPayload,
    SessionStartPayload,
    SessionEndPayload,
    UserPromptSubmitPayload,
]

class ClaudeEvent(BaseModel):
    """Stored Claude event with metadata."""
    event_id: str = Field(default_factory=lambda: f"evt_{int(time.time()*1000)}")
    timestamp: float = Field(default_factory=time.time)
    event_type: str
    payload: EventPayload
    raw_payload: Dict[str, Any]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

### Event Capture CLI (Called by Claude) - Async Version

```python
# src/claude_hooks/cli/capture.py
import json
import sys
import asyncio
import typer
from typing import Optional
import structlog
from claude_hooks.core.storage import AsyncStorageManager
from claude_hooks.core.events import ClaudeEvent, EventPayload
from claude_hooks.utils.json_utils import parse_event_payload

logger = structlog.get_logger()

app = typer.Typer(name="capture", help="Event capture commands (called by Claude)")

def read_stdin_json() -> dict:
    """Read and parse JSON data from stdin.
    
    Returns:
        dict: Parsed JSON payload from Claude.
    
    Raises:
        typer.Exit: If JSON is invalid or stdin is empty.
        
    Example:
        >>> # Called by Claude Code with JSON via stdin
        >>> data = read_stdin_json()
        >>> assert "session_id" in data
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
        raise typer.Exit(1)

async def _capture_event_async(event_type: str, db_path: Optional[str]) -> None:
    """Async helper for capturing events."""
    raw_payload = read_stdin_json()
    
    try:
        # Parse and validate payload
        payload = parse_event_payload(event_type, raw_payload)
        event = ClaudeEvent(
            event_type=event_type,
            payload=payload,
            raw_payload=raw_payload
        )
        
        # Store in database
        storage = AsyncStorageManager(db_path)
        await storage.initialize()
        await storage.store_event(event)
        await storage.close()
        
        logger.info(
            f"{event_type} event captured",
            session_id=payload.session_id,
            tool_name=getattr(payload, 'tool_name', None),
            event_id=event.event_id
        )
        
    except Exception as e:
        logger.error(f"Failed to capture {event_type} event", error=str(e))
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)

@app.command("pre-tool-use")
def capture_pre_tool_use(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture PreToolUse events (called by Claude).
    
    This command is intended to be called by Claude Code via hooks configuration.
    It reads JSON event data from stdin and stores it in the database.
    
    Example Configuration in .claude/settings.json:
        ```json
        {
          "hooks": {
            "PreToolUse": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command",
                    "command": "claude-hooks capture pre-tool-use"
                  }
                ]
              }
            ]
          }
        }
        ```
        
    Example Usage:
        ```bash
        # Claude calls this automatically
        echo '{"session_id":"abc","tool_name":"Bash","tool_input":{...}}' | claude-hooks capture pre-tool-use
        
        # With PostgreSQL
        claude-hooks capture pre-tool-use --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    asyncio.run(_capture_event_async("PreToolUse", db_path))

@app.command("post-tool-use") 
def capture_post_tool_use(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture PostToolUse events (called by Claude).
    
    This command captures tool completion events with both input and response data.
    
    Example Configuration:
        ```json
        {
          "hooks": {
            "PostToolUse": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command", 
                    "command": "claude-hooks capture post-tool-use"
                  }
                ]
              }
            ]
          }
        }
        ```
    """
    asyncio.run(_capture_event_async("PostToolUse", db_path))

@app.command("notification")
def capture_notification(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture Notification events (called by Claude).
    
    Example Configuration:
        ```json
        {
          "hooks": {
            "Notification": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command",
                    "command": "claude-hooks capture notification"
                  }
                ]
              }
            ]
          }
        }
        ```
    """
    asyncio.run(_capture_event_async("Notification", db_path))

@app.command("stop")
def capture_stop(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture Stop events (called by Claude).
    
    Example Configuration:
        ```json
        {
          "hooks": {
            "Stop": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command",
                    "command": "claude-hooks capture stop"
                  }
                ]
              }
            ]
          }
        }
        ```
    """
    asyncio.run(_capture_event_async("Stop", db_path))

@app.command("session-start")
def capture_session_start(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture SessionStart events (called by Claude).
    
    Example Configuration:
        ```json
        {
          "hooks": {
            "SessionStart": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command",
                    "command": "claude-hooks capture session-start"
                  }
                ]
              }
            ]
          }
        }
        ```
    """
    asyncio.run(_capture_event_async("SessionStart", db_path))

@app.command("session-end")
def capture_session_end(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """Capture SessionEnd events (called by Claude).
    
    Example Configuration:
        ```json
        {
          "hooks": {
            "SessionEnd": [
              {
                "matcher": "",
                "hooks": [
                  {
                    "type": "command",
                    "command": "claude-hooks capture session-end"
                  }
                ]
              }
            ]
          }
        }
        ```
    """
    asyncio.run(_capture_event_async("SessionEnd", db_path))
```

### Storage Manager

```python
# src/claude_hooks/core/storage.py
import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
import structlog
from claude_hooks.core.models import ClaudeEvent

logger = structlog.get_logger()

class StorageManager:
    """SQLite storage manager for Claude events."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize storage manager.
        
        Args:
            db_path: Path to SQLite database file. Defaults to "claude_events.db".
            
        Example:
            ```python
            storage = StorageManager("./events.db")
            storage.initialize()
            ```
        """
        self.db_path = Path(db_path or "claude_events.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper error handling.
        
        Yields:
            sqlite3.Connection: Database connection.
            
        Example:
            ```python
            storage = StorageManager()
            with storage.get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM claude_events")
                count = cursor.fetchone()[0]
            ```
        """
        conn = None
        try:
            conn = sqlite3.connect(
                self.db_path,
                timeout=30.0,
                check_same_thread=False
            )
            conn.row_factory = sqlite3.Row
            # Enable JSON1 extension
            conn.enable_load_extension(True)
            yield conn
        finally:
            if conn:
                conn.close()
    
    def initialize(self) -> None:
        """Initialize database schema.
        
        Creates tables and indexes if they don't exist.
        
        Example:
            ```python
            storage = StorageManager()
            storage.initialize()
            # Database is now ready for use
            ```
        """
        with self.get_connection() as conn:
            # Main events table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS claude_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT UNIQUE NOT NULL,
                    timestamp REAL NOT NULL,
                    event_type TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    
                    -- Common fields
                    transcript_path TEXT,
                    cwd TEXT,
                    hook_event_name TEXT,
                    
                    -- Tool-specific fields
                    tool_name TEXT,
                    tool_input JSON,
                    tool_response JSON,
                    
                    -- Other event data
                    notification_message TEXT,
                    notification_title TEXT,
                    stop_hook_active BOOLEAN,
                    
                    -- Raw payload and metadata
                    raw_payload JSON NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Sessions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    first_event_time REAL,
                    last_event_time REAL,
                    event_count INTEGER DEFAULT 0,
                    project_path TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_events_timestamp ON claude_events(timestamp)",
                "CREATE INDEX IF NOT EXISTS idx_events_type_session ON claude_events(event_type, session_id)",
                "CREATE INDEX IF NOT EXISTS idx_events_tool_name ON claude_events(tool_name) WHERE tool_name IS NOT NULL",
                "CREATE INDEX IF NOT EXISTS idx_events_session_time ON claude_events(session_id, timestamp)",
            ]
            
            for index_sql in indexes:
                conn.execute(index_sql)
            
            conn.commit()
            logger.info("Database initialized", db_path=str(self.db_path))
    
    def store_event(self, event: ClaudeEvent) -> None:
        """Store a Claude event in the database.
        
        Args:
            event: Claude event to store.
            
        Example:
            ```python
            from claude_hooks.core.models import ClaudeEvent, PreToolUsePayload
            
            payload = PreToolUsePayload(
                session_id="abc123",
                transcript_path="/tmp/transcript.jsonl", 
                cwd="/project",
                hook_event_name="PreToolUse",
                tool_name="Bash",
                tool_input={"command": "ls -la"}
            )
            event = ClaudeEvent(event_type="PreToolUse", payload=payload, raw_payload={...})
            
            storage = StorageManager()
            storage.store_event(event)
            ```
        """
        with self.get_connection() as conn:
            # Extract common fields
            payload_dict = event.payload.dict()
            
            # Insert event
            conn.execute("""
                INSERT OR REPLACE INTO claude_events (
                    event_id, timestamp, event_type, session_id,
                    transcript_path, cwd, hook_event_name,
                    tool_name, tool_input, tool_response,
                    notification_message, notification_title, stop_hook_active,
                    raw_payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event.event_id,
                event.timestamp,
                event.event_type,
                payload_dict["session_id"],
                payload_dict.get("transcript_path"),
                payload_dict.get("cwd"),
                payload_dict.get("hook_event_name"),
                payload_dict.get("tool_name"),
                json.dumps(payload_dict.get("tool_input")) if payload_dict.get("tool_input") else None,
                json.dumps(payload_dict.get("tool_response")) if payload_dict.get("tool_response") else None,
                payload_dict.get("message"),  # For notifications
                payload_dict.get("title"),    # For notifications
                payload_dict.get("stop_hook_active"),
                json.dumps(event.raw_payload)
            ))
            
            # Update session tracking
            conn.execute("""
                INSERT OR REPLACE INTO sessions (
                    session_id, first_event_time, last_event_time, 
                    event_count, project_path
                ) VALUES (
                    ?,
                    COALESCE((SELECT first_event_time FROM sessions WHERE session_id = ?), ?),
                    ?,
                    COALESCE((SELECT event_count FROM sessions WHERE session_id = ?), 0) + 1,
                    ?
                )
            """, (
                payload_dict["session_id"],
                payload_dict["session_id"],
                event.timestamp,
                event.timestamp,
                payload_dict["session_id"],
                payload_dict.get("cwd")
            ))
            
            conn.commit()
            logger.debug("Event stored", event_id=event.event_id, event_type=event.event_type)
    
    def get_events(
        self,
        event_type: Optional[str] = None,
        session_id: Optional[str] = None,
        tool_name: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Query events from the database.
        
        Args:
            event_type: Filter by event type.
            session_id: Filter by session ID.
            tool_name: Filter by tool name.
            limit: Maximum number of events to return.
            offset: Number of events to skip.
            
        Returns:
            List of event dictionaries.
            
        Example:
            ```python
            storage = StorageManager()
            
            # Get all PreToolUse events
            events = storage.get_events(event_type="PreToolUse", limit=50)
            
            # Get events for a specific session
            session_events = storage.get_events(session_id="abc123")
            
            # Get bash command events
            bash_events = storage.get_events(tool_name="Bash")
            ```
        """
        conditions = []
        params = []
        
        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type)
            
        if session_id:
            conditions.append("session_id = ?")
            params.append(session_id)
            
        if tool_name:
            conditions.append("tool_name = ?")
            params.append(tool_name)
        
        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)
        
        query = f"""
            SELECT * FROM claude_events
            {where_clause}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_session_stats(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a session.
        
        Args:
            session_id: Session ID to get stats for.
            
        Returns:
            Session statistics or None if session not found.
            
        Example:
            ```python
            storage = StorageManager()
            stats = storage.get_session_stats("abc123")
            if stats:
                print(f"Session had {stats['event_count']} events")
                print(f"Duration: {stats['duration']} seconds")
            ```
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT 
                    s.*,
                    (s.last_event_time - s.first_event_time) as duration,
                    COUNT(CASE WHEN e.event_type = 'PreToolUse' THEN 1 END) as tool_use_count,
                    COUNT(CASE WHEN e.event_type = 'Notification' THEN 1 END) as notification_count
                FROM sessions s
                LEFT JOIN claude_events e ON s.session_id = e.session_id
                WHERE s.session_id = ?
                GROUP BY s.session_id
            """, (session_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
```

### Query and Analysis CLI - Async Version

```python
# src/claude_hooks/cli/query.py
import asyncio
import typer
from rich.console import Console
from rich.table import Table
from rich import box
from typing import Optional
from datetime import datetime, timezone
import json
from claude_hooks.core.storage import AsyncStorageManager

console = Console()
app = typer.Typer(name="query", help="Query and analyze captured events")

async def _list_events_async(
    event_type: Optional[str],
    session_id: Optional[str], 
    tool_name: Optional[str],
    limit: int,
    db_path: Optional[str]
) -> None:
    """Async helper for listing events."""
    storage = AsyncStorageManager(db_path)
    await storage.initialize()
    
    try:
        events = await storage.get_events(
            event_type=event_type,
            session_id=session_id,
            tool_name=tool_name,
            limit=limit
        )
        
        if not events:
            console.print("🔍 No events found matching the criteria.")
            return
        
        table = Table(
            title=f"📊 Claude Events ({len(events)} shown)",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold blue"
        )
        
        table.add_column("Time", style="cyan", width=12)
        table.add_column("Type", style="magenta", width=15)
        table.add_column("Tool", style="green", width=12)
        table.add_column("Session", style="yellow", width=10)
        table.add_column("Details", style="white", width=40)
        
        for event in events:
            timestamp = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
            time_str = timestamp.strftime("%H:%M:%S")
            
            details = ""
            if event.tool_name:
                if event.tool_input:
                    tool_input = event.tool_input
                    if 'command' in tool_input:
                        details = f"Command: {tool_input['command'][:30]}..."
                    elif 'file_path' in tool_input:
                        details = f"File: {tool_input['file_path']}"
            elif event.notification_message:
                details = f"Message: {event.notification_message[:30]}..."
            
            table.add_row(
                time_str,
                event.event_type,
                event.tool_name or "-",
                event.session_id[:8] + "..." if event.session_id else "-",
                details
            )
        
        console.print(table)
        
    finally:
        await storage.close()

@app.command("list")
def list_events(
    event_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by event type"),
    session_id: Optional[str] = typer.Option(None, "--session", "-s", help="Filter by session ID"),
    tool_name: Optional[str] = typer.Option(None, "--tool", help="Filter by tool name"),
    limit: int = typer.Option(50, "--limit", "-l", help="Number of events to show"),
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """📋 List captured Claude events.
    
    Example:
        ```bash
        # List recent events
        claude-hooks query list
        
        # List PreToolUse events
        claude-hooks query list --type PreToolUse
        
        # List events for a session
        claude-hooks query list --session abc123
        
        # List Bash tool events
        claude-hooks query list --tool Bash --limit 100
        
        # Use PostgreSQL
        claude-hooks query list --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    asyncio.run(_list_events_async(event_type, session_id, tool_name, limit, db_path))

async def _show_session_async(session_id: str, db_path: Optional[str]) -> None:
    """Async helper for showing session details."""
    storage = AsyncStorageManager(db_path)
    await storage.initialize()
    
    try:
        stats = await storage.get_session_stats(session_id)
        if not stats:
            console.print(f"❌ Session '{session_id}' not found.")
            return
        
        console.print(f"\n📊 [bold blue]Session Analysis: {session_id}[/bold blue]\n")
        
        # Session overview
        overview_table = Table(box=box.SIMPLE, show_header=False)
        overview_table.add_row("📅 Duration", f"{stats['duration']:.1f} seconds" if stats['duration'] else "Single event")
        overview_table.add_row("🎯 Total Events", str(stats['event_count']))
        overview_table.add_row("⚡ Tool Uses", str(stats['tool_use_count']))
        overview_table.add_row("🔔 Notifications", str(stats['notification_count']))
        overview_table.add_row("🛑 Stops", str(stats['stop_count']))
        overview_table.add_row("📁 Project Path", stats['project_path'] or "Unknown")
        
        console.print(overview_table)
        console.print()
        
        # Event timeline
        events = await storage.get_events(session_id=session_id, limit=1000)
        
        timeline_table = Table(
            title="Event Timeline",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold blue"
        )
        timeline_table.add_column("Time", style="cyan")
        timeline_table.add_column("Event", style="magenta")
        timeline_table.add_column("Details", style="white")
        
        for event in reversed(events):  # Show chronologically
            timestamp = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
            time_str = timestamp.strftime("%H:%M:%S.%f")[:-3]
            
            details = ""
            if event.event_type in ['PreToolUse', 'PostToolUse']:
                details = f"{event.tool_name}"
                if event.tool_input:
                    tool_input = event.tool_input
                    if 'command' in tool_input:
                        details += f": {tool_input['command'][:40]}..."
            elif event.event_type == 'Notification':
                details = event.notification_message[:50] + "..." if len(event.notification_message) > 50 else event.notification_message
            
            timeline_table.add_row(time_str, event.event_type, details)
        
        console.print(timeline_table)
        
    finally:
        await storage.close()

@app.command("session")
def show_session(
    session_id: str = typer.Argument(help="Session ID to analyze"),
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """🔍 Analyze a specific session in detail.
    
    Example:
        ```bash
        claude-hooks query session abc123def456
        
        # With PostgreSQL
        claude-hooks query session abc123 --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    asyncio.run(_show_session_async(session_id, db_path))

async def _show_stats_async(db_path: Optional[str]) -> None:
    """Async helper for showing overall stats."""
    storage = AsyncStorageManager(db_path)
    await storage.initialize()
    
    try:
        stats = await storage.get_overall_stats()
        
        console.print("\n📊 [bold blue]Overall Statistics[/bold blue]\n")
        
        # Main stats
        main_table = Table(box=box.SIMPLE, show_header=False)
        main_table.add_row("📈 Total Events", f"{stats['total_events']:,}")
        main_table.add_row("🎭 Sessions", f"{stats['total_sessions']:,}")
        main_table.add_row("⚡ Pre-Tool Uses", f"{stats['pre_tool_use_count']:,}")
        main_table.add_row("✅ Post-Tool Uses", f"{stats['post_tool_use_count']:,}")
        main_table.add_row("🔔 Notifications", f"{stats['notification_count']:,}")
        main_table.add_row("💻 Bash Commands", f"{stats['bash_command_count']:,}")
        
        if stats['first_event']:
            first_time = datetime.fromtimestamp(stats['first_event'], tz=timezone.utc)
            main_table.add_row("📅 First Event", first_time.strftime("%Y-%m-%d %H:%M:%S"))
            
        if stats['last_event']:
            last_time = datetime.fromtimestamp(stats['last_event'], tz=timezone.utc)
            main_table.add_row("🕐 Last Event", last_time.strftime("%Y-%m-%d %H:%M:%S"))
        
        console.print(main_table)
        console.print()
        
        # Top tools
        if stats['top_tools']:
            tools_table = Table(
                title="🔧 Most Used Tools",
                box=box.ROUNDED,
                show_header=True,
                header_style="bold green"
            )
            tools_table.add_column("Tool", style="cyan")
            tools_table.add_column("Count", style="yellow", justify="right")
            
            for tool_name, count in stats['top_tools']:
                tools_table.add_row(tool_name, f"{count:,}")
            
            console.print(tools_table)
            
    finally:
        await storage.close()

@app.command("stats")
def show_stats(
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """📈 Show overall statistics.
    
    Example:
        ```bash
        claude-hooks query stats
        
        # With PostgreSQL  
        claude-hooks query stats --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    asyncio.run(_show_stats_async(db_path))

@app.command("export")
def export_events(
    output_path: str = typer.Argument(help="Output file path (.json or .csv)"),
    event_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by event type"),
    session_id: Optional[str] = typer.Option(None, "--session", "-s", help="Filter by session ID"),
    limit: int = typer.Option(1000, "--limit", "-l", help="Number of events to export"),
    db_path: Optional[str] = typer.Option(None, "--db", help="Database URL (SQLite or PostgreSQL)")
):
    """📤 Export events to JSON or CSV format.
    
    Example:
        ```bash
        # Export to JSON
        claude-hooks query export events.json --limit 500
        
        # Export specific event type to CSV
        claude-hooks query export bash_commands.csv --type PreToolUse --tool Bash
        
        # Export session data
        claude-hooks query export session_abc123.json --session abc123
        ```
    """
    async def _export_async():
        storage = AsyncStorageManager(db_path)
        await storage.initialize()
        
        try:
            events = await storage.get_events(
                event_type=event_type,
                session_id=session_id,
                limit=limit
            )
            
            if not events:
                console.print("❌ No events found to export.")
                return
                
            import pandas as pd
            from pathlib import Path
            
            # Convert SQLAlchemy models to dicts
            event_dicts = []
            for event in events:
                event_dict = {
                    'event_id': event.event_id,
                    'timestamp': event.timestamp,
                    'event_type': event.event_type,
                    'session_id': event.session_id,
                    'tool_name': event.tool_name,
                    'cwd': event.cwd,
                    'created_at': event.created_at.isoformat() if event.created_at else None,
                }
                
                # Add tool input/response if available
                if event.tool_input:
                    event_dict.update({f"tool_input_{k}": v for k, v in event.tool_input.items()})
                if event.tool_response:
                    event_dict.update({f"tool_response_{k}": v for k, v in event.tool_response.items()})
                
                # Add notification data
                if event.notification_message:
                    event_dict['notification_message'] = event.notification_message
                    event_dict['notification_title'] = event.notification_title
                
                event_dicts.append(event_dict)
            
            output_file = Path(output_path)
            
            if output_file.suffix.lower() == '.csv':
                # Export to CSV
                df = pd.DataFrame(event_dicts)
                df.to_csv(output_file, index=False)
                console.print(f"✅ Exported {len(event_dicts)} events to CSV: {output_file}")
            else:
                # Export to JSON
                import json
                with open(output_file, 'w') as f:
                    json.dump(event_dicts, f, indent=2, default=str)
                console.print(f"✅ Exported {len(event_dicts)} events to JSON: {output_file}")
                
        finally:
            await storage.close()
    
    asyncio.run(_export_async())
```

### Setup and Configuration CLI - Enhanced for SQLAlchemy

```python
# src/claude_hooks/cli/setup.py
import asyncio
import typer
from rich.console import Console
from rich.prompt import Confirm, Prompt
from rich.syntax import Syntax
from rich.panel import Panel
import json
from pathlib import Path
from claude_hooks.core.storage import AsyncStorageManager

console = Console()
app = typer.Typer(name="setup", help="Setup and configure hooks")

@app.command("init")
def init_hooks(
    config_path: Path = typer.Option(Path(".claude/settings.json"), "--config", "-c", help="Path to Claude settings"),
    global_config: bool = typer.Option(False, "--global", "-g", help="Configure global user settings"),
    db_url: str = typer.Option("sqlite+aiosqlite:///claude_events.db", "--db", help="Database URL (SQLite or PostgreSQL)"),
    postgres: bool = typer.Option(False, "--postgres", help="Use PostgreSQL (will prompt for connection details)")
):
    """🚀 Initialize Claude hooks configuration.
    
    This command sets up the .claude/settings.json file with hooks that point to our
    event capture commands. Claude Code will then automatically call our CLI when
    lifecycle events occur.
    
    Example:
        ```bash
        # Setup hooks for current project (SQLite)
        claude-hooks setup init
        
        # Setup global user hooks  
        claude-hooks setup init --global
        
        # Setup with PostgreSQL
        claude-hooks setup init --postgres
        
        # Custom database URL
        claude-hooks setup init --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    if global_config:
        config_path = Path.home() / ".claude" / "settings.json"
    
    # Handle PostgreSQL setup
    final_db_url = db_url
    if postgres:
        console.print("\n🐘 [bold blue]PostgreSQL Configuration[/bold blue]")
        
        host = Prompt.ask("Database host", default="localhost")
        port = Prompt.ask("Database port", default="5432")
        database = Prompt.ask("Database name", default="claude_events")
        username = Prompt.ask("Username")
        password = Prompt.ask("Password", password=True)
        
        final_db_url = f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{database}"
        
        console.print(f"\n✅ Database URL: [dim]postgresql+asyncpg://{username}:***@{host}:{port}/{database}[/dim]")
    
    console.print(f"\n🔧 [bold blue]Setting up Claude hooks configuration[/bold blue]")
    console.print(f"📁 Config file: {config_path}")
    console.print(f"💾 Database: {final_db_url}")
    console.print()
    
    # Create .claude directory if it doesn't exist
    config_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Load existing config or create new one
    config = {}
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            console.print("✅ Loaded existing configuration")
        except json.JSONDecodeError:
            console.print("⚠️  Warning: Existing config file has invalid JSON, starting fresh")
    
    # Ensure hooks section exists
    if "hooks" not in config:
        config["hooks"] = {}
    
    # Ask which events to capture
    events_to_capture = []
    
    console.print("\n🎯 [bold]Select which Claude events to capture:[/bold]")
    
    event_options = [
        ("PreToolUse", "Capture before tool execution (can block/modify)"),
        ("PostToolUse", "Capture after tool completion"), 
        ("Notification", "Capture Claude notifications"),
        ("Stop", "Capture when Claude finishes responding"),
        ("SessionStart", "Capture session start events"),
        ("SessionEnd", "Capture session end events"),
    ]
    
    for event_name, description in event_options:
        if Confirm.ask(f"  • {event_name}: {description}"):
            events_to_capture.append(event_name)
    
    if not events_to_capture:
        console.print("❌ No events selected. Exiting.")
        return
    
    # Generate hook commands
    base_command = "claude-hooks capture"
    if final_db_url != "sqlite+aiosqlite:///claude_events.db":
        base_command += f" --db '{final_db_url}'"
    
    command_mapping = {
        "PreToolUse": f"{base_command} pre-tool-use",
        "PostToolUse": f"{base_command} post-tool-use", 
        "Notification": f"{base_command} notification",
        "Stop": f"{base_command} stop",
        "SessionStart": f"{base_command} session-start",
        "SessionEnd": f"{base_command} session-end",
    }
    
    # Update configuration
    for event_name in events_to_capture:
        config["hooks"][event_name] = [
            {
                "matcher": "",  # Empty matcher = capture all
                "hooks": [
                    {
                        "type": "command",
                        "command": command_mapping[event_name]
                    }
                ]
            }
        ]
    
    # Write configuration
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    console.print(f"\n✅ [bold green]Configuration updated![/bold green]")
    console.print(f"📝 Added hooks for: {', '.join(events_to_capture)}")
    
    # Show generated config
    console.print(f"\n📋 [bold]Generated configuration:[/bold]")
    config_json = json.dumps(config.get("hooks", {}), indent=2)
    syntax = Syntax(config_json, "json", theme="monokai", line_numbers=True)
    console.print(syntax)
    
    # Initialize database
    console.print(f"\n💾 [bold]Initializing database...[/bold]")
    
    async def init_db():
        storage = AsyncStorageManager(final_db_url)
        try:
            await storage.initialize()
            console.print(f"✅ Database ready at: [green]{final_db_url}[/green]")
        except Exception as e:
            console.print(f"❌ Database initialization failed: {e}")
            console.print("\n🔧 [yellow]Troubleshooting tips:[/yellow]")
            if "postgresql" in final_db_url:
                console.print("  • Ensure PostgreSQL server is running")
                console.print("  • Check database credentials and permissions")
                console.print("  • Install asyncpg: pip install asyncpg")
            else:
                console.print("  • Check file permissions for SQLite database")
                console.print("  • Ensure parent directory exists and is writable")
            raise typer.Exit(1)
        finally:
            await storage.close()
    
    asyncio.run(init_db())
    
    # Final instructions
    console.print(f"\n🎉 [bold green]Setup complete![/bold green]")
    
    database_type = "PostgreSQL" if "postgresql" in final_db_url else "SQLite"
    
    instructions_panel = Panel.fit(
        f"""
📌 [bold]Next steps:[/bold]
1. Restart Claude Code to load the new hooks
2. The hooks will now automatically capture events to: {database_type}
3. Use 'claude-hooks query list' to view captured events
4. Use 'claude-hooks query stats' to see statistics

🔍 [bold]Monitoring commands:[/bold]
• Live monitoring: [cyan]claude-hooks monitor live[/cyan]
• Query events: [cyan]claude-hooks query list --type PreToolUse[/cyan]
• Session analysis: [cyan]claude-hooks query session <session_id>[/cyan]
• Export data: [cyan]claude-hooks query export events.json[/cyan]

💾 [bold]Database commands:[/bold]
• View stats: [cyan]claude-hooks query stats[/cyan]
• Switch database: [cyan]claude-hooks setup migrate[/cyan]
        """,
        title="🚀 Claude Hooks Framework Ready",
        border_style="green"
    )
    console.print(instructions_panel)

@app.command("validate")
def validate_config(
    config_path: Path = typer.Option(Path(".claude/settings.json"), "--config", "-c", help="Path to Claude settings")
):
    """✅ Validate hooks configuration.
    
    Example:
        ```bash
        claude-hooks setup validate
        claude-hooks setup validate --config ~/.claude/settings.json
        ```
    """
    console.print(f"🔍 [bold blue]Validating configuration: {config_path}[/bold blue]")
    
    if not config_path.exists():
        console.print(f"❌ Configuration file not found: {config_path}")
        return
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        console.print(f"❌ Invalid JSON in configuration file: {e}")
        return
    
    if "hooks" not in config:
        console.print("⚠️  No hooks section found in configuration")
        return
    
    hooks = config["hooks"]
    console.print(f"✅ Found {len(hooks)} hook event types configured")
    
    # Validate each hook
    valid_events = ["PreToolUse", "PostToolUse", "Notification", "Stop", "SessionStart", "SessionEnd"]
    our_commands = ["claude-hooks capture"]
    
    for event_type, matchers in hooks.items():
        console.print(f"\n🎯 [bold]{event_type}[/bold]:")
        
        if event_type not in valid_events:
            console.print(f"  ⚠️  Warning: '{event_type}' is not a standard Claude event type")
        
        for i, matcher_config in enumerate(matchers):
            console.print(f"  📋 Matcher {i+1}:")
            console.print(f"    Pattern: '{matcher_config.get('matcher', '')}' (empty = all)")
            
            hook_commands = matcher_config.get('hooks', [])
            console.print(f"    Commands: {len(hook_commands)}")
            
            for j, hook in enumerate(hook_commands):
                command = hook.get('command', '')
                console.print(f"      {j+1}. {command}")
                
                # Check if it's our command
                if any(cmd in command for cmd in our_commands):
                    console.print(f"         ✅ Claude Hooks Framework command detected")
                else:
                    console.print(f"         ℹ️  Custom command")
    
    console.print(f"\n✅ [bold green]Configuration validation complete[/bold green]")

@app.command("migrate")
def migrate_database(
    from_db: str = typer.Option(None, "--from", help="Source database URL"),
    to_db: str = typer.Option(None, "--to", help="Destination database URL"),
    batch_size: int = typer.Option(1000, "--batch-size", help="Number of records per batch")
):
    """🔄 Migrate data between databases (SQLite ↔ PostgreSQL).
    
    Example:
        ```bash
        # SQLite to PostgreSQL
        claude-hooks setup migrate \\
          --from "sqlite+aiosqlite:///claude_events.db" \\
          --to "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
          
        # PostgreSQL to SQLite  
        claude-hooks setup migrate \\
          --from "postgresql+asyncpg://user:pass@localhost:5432/claude_events" \\
          --to "sqlite+aiosqlite:///backup_events.db"
        ```
    """
    if not from_db:
        from_db = Prompt.ask("Source database URL")
    if not to_db:
        to_db = Prompt.ask("Destination database URL")
    
    console.print(f"🔄 [bold blue]Migrating data[/bold blue]")
    console.print(f"📤 From: {from_db}")
    console.print(f"📥 To: {to_db}")
    
    async def migrate_async():
        source_storage = AsyncStorageManager(from_db)
        dest_storage = AsyncStorageManager(to_db)
        
        try:
            # Initialize both databases
            await source_storage.initialize()
            await dest_storage.initialize()
            
            # Get total count for progress
            source_stats = await source_storage.get_overall_stats()
            total_events = source_stats['total_events']
            
            console.print(f"📊 Found {total_events:,} events to migrate")
            
            if total_events == 0:
                console.print("✅ No events to migrate")
                return
            
            # Confirm migration
            if not Confirm.ask(f"Migrate {total_events:,} events?"):
                console.print("❌ Migration cancelled")
                return
            
            # Migrate in batches
            migrated = 0
            offset = 0
            
            with console.status("[bold green]Migrating events...") as status:
                while migrated < total_events:
                    # Get batch from source
                    events = await source_storage.get_events(
                        limit=batch_size, 
                        offset=offset
                    )
                    
                    if not events:
                        break
                    
                    # Convert to ClaudeEvent objects and store in destination
                    from claude_hooks.core.events import ClaudeEvent
                    from claude_hooks.utils.json_utils import parse_event_payload
                    
                    for event_model in events:
                        # Reconstruct ClaudeEvent from model
                        raw_payload = event_model.raw_payload
                        payload = parse_event_payload(event_model.event_type, raw_payload)
                        
                        claude_event = ClaudeEvent(
                            event_id=event_model.event_id,
                            timestamp=event_model.timestamp,
                            event_type=event_model.event_type,
                            payload=payload,
                            raw_payload=raw_payload
                        )
                        
                        await dest_storage.store_event(claude_event)
                    
                    migrated += len(events)
                    offset += batch_size
                    
                    status.update(f"[bold green]Migrated {migrated:,}/{total_events:,} events")
            
            console.print(f"✅ [bold green]Migration complete![/bold green]")
            console.print(f"📊 Migrated {migrated:,} events successfully")
            
        except Exception as e:
            console.print(f"❌ Migration failed: {e}")
            raise typer.Exit(1)
        finally:
            await source_storage.close()
            await dest_storage.close()
    
    asyncio.run(migrate_async())

@app.command("test-connection")
def test_connection(
    db_url: str = typer.Option(None, "--db", help="Database URL to test")
):
    """🧪 Test database connection.
    
    Example:
        ```bash
        claude-hooks setup test-connection --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        ```
    """
    if not db_url:
        db_url = Prompt.ask("Database URL to test")
    
    console.print(f"🧪 [bold blue]Testing database connection[/bold blue]")
    console.print(f"🔗 URL: {db_url}")
    
    async def test_async():
        storage = AsyncStorageManager(db_url)
        try:
            console.print("⏳ Connecting...")
            await storage.initialize()
            
            console.print("✅ Connection successful!")
            
            # Get some basic info
            stats = await storage.get_overall_stats()
            console.print(f"📊 Database contains {stats['total_events']:,} events across {stats['total_sessions']:,} sessions")
            
        except Exception as e:
            console.print(f"❌ Connection failed: {e}")
            
            # Provide troubleshooting tips
            if "postgresql" in db_url:
                console.print("""
🔧 [yellow]PostgreSQL troubleshooting:[/yellow]
  • Check if PostgreSQL server is running
  • Verify database credentials and permissions
  • Ensure database exists: CREATE DATABASE claude_events;
  • Install asyncpg driver: pip install asyncpg
                """)
            else:
                console.print("""
🔧 [yellow]SQLite troubleshooting:[/yellow]
  • Check file path permissions
  • Ensure parent directories exist
  • Install aiosqlite driver: pip install aiosqlite
                """)
            raise typer.Exit(1)
        finally:
            await storage.close()
    
    asyncio.run(test_async())
```

### Main CLI Entry Point

```python
# src/claude_hooks/cli/main.py
import typer
from claude_hooks.cli.capture import app as capture_app
from claude_hooks.cli.query import app as query_app  
from claude_hooks.cli.setup import app as setup_app
from claude_hooks.cli.monitor import app as monitor_app

app = typer.Typer(
    name="claude-hooks",
    help="🪝 Claude Code Hooks Event Capture & Analysis Framework",
    rich_markup_mode="rich"
)

# Add subcommands
app.add_typer(capture_app, name="capture", help="Event capture commands (called by Claude)")
app.add_typer(query_app, name="query", help="Query and analyze events") 
app.add_typer(setup_app, name="setup", help="Setup and configure hooks")
app.add_typer(monitor_app, name="monitor", help="Real-time monitoring")

@app.command("version")
def show_version():
    """Show version information."""
    typer.echo("Claude Hooks Framework v1.0.0")

if __name__ == "__main__":
    app()
```

### Real-Time Monitoring CLI

```python
# src/claude_hooks/cli/monitor.py
import asyncio
import time
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import typer
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.align import Align
from rich import box
from claude_hooks.core.storage import AsyncStorageManager

console = Console()
app = typer.Typer(name="monitor", help="Real-time monitoring and dashboard")

class EventMonitor:
    """Real-time event monitoring with live updates."""
    
    def __init__(self, db_url: Optional[str] = None, refresh_rate: float = 1.0):
        """Initialize monitor.
        
        Args:
            db_url: Database URL to monitor.
            refresh_rate: Update frequency in seconds.
            
        Example:
            ```python
            monitor = EventMonitor("postgresql+asyncpg://user:pass@localhost:5432/claude_events")
            await monitor.start_monitoring()
            ```
        """
        self.storage = AsyncStorageManager(db_url)
        self.refresh_rate = refresh_rate
        self._running = False
        self._last_stats: Dict[str, Any] = {}
        
    async def get_live_stats(self) -> Dict[str, Any]:
        """Get current statistics for live display.
        
        Returns:
            Dictionary with current stats and deltas from last check.
            
        Example:
            ```python
            monitor = EventMonitor()
            stats = await monitor.get_live_stats()
            print(f"Events per minute: {stats['events_per_minute']}")
            ```
        """
        current_stats = await self.storage.get_overall_stats()
        current_time = time.time()
        
        # Calculate deltas if we have previous stats
        deltas = {}
        if self._last_stats and 'timestamp' in self._last_stats:
            time_diff = current_time - self._last_stats['timestamp']
            if time_diff > 0:
                event_diff = current_stats['total_events'] - self._last_stats.get('total_events', 0)
                deltas['events_per_minute'] = (event_diff / time_diff) * 60
                deltas['new_events'] = event_diff
        
        # Get recent events for activity feed
        recent_events = await self.storage.get_events(limit=10)
        
        stats = {
            **current_stats,
            **deltas,
            'recent_events': recent_events,
            'timestamp': current_time,
            'last_updated': datetime.now(timezone.utc).strftime("%H:%M:%S")
        }
        
        self._last_stats = stats
        return stats

    def create_dashboard(self, stats: Dict[str, Any]) -> Layout:
        """Create rich dashboard layout.
        
        Args:
            stats: Current statistics to display.
            
        Returns:
            Rich Layout object for the dashboard.
            
        Example:
            ```python
            monitor = EventMonitor()
            stats = await monitor.get_live_stats()
            layout = monitor.create_dashboard(stats)
            ```
        """
        layout = Layout()
        
        # Split into sections
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main", ratio=1),
            Layout(name="footer", size=3)
        )
        
        layout["main"].split_row(
            Layout(name="left", ratio=2),
            Layout(name="right", ratio=1)
        )
        
        # Header with title and timestamp
        header_panel = Panel(
            Align.center(f"🪝 [bold blue]Claude Hooks Monitor[/bold blue] - Last Updated: {stats.get('last_updated', 'Never')}"),
            style="white on blue"
        )
        layout["header"].update(header_panel)
        
        # Left panel: Main stats
        main_table = Table(title="📊 Live Statistics", box=box.ROUNDED)
        main_table.add_column("Metric", style="cyan", width=20)
        main_table.add_column("Value", style="white", width=15)  
        main_table.add_column("Change", style="green", width=15)
        
        metrics = [
            ("Total Events", f"{stats.get('total_events', 0):,}", f"+{stats.get('new_events', 0)}" if stats.get('new_events', 0) > 0 else ""),
            ("Sessions", f"{stats.get('total_sessions', 0):,}", ""),
            ("Tool Uses", f"{stats.get('pre_tool_use_count', 0):,}", ""),
            ("Notifications", f"{stats.get('notification_count', 0):,}", ""),
            ("Events/min", f"{stats.get('events_per_minute', 0):.1f}", ""),
        ]
        
        for metric, value, change in metrics:
            main_table.add_row(metric, value, change)
        
        layout["left"].update(main_table)
        
        # Right panel: Recent activity
        activity_table = Table(title="🕐 Recent Events", box=box.SIMPLE)
        activity_table.add_column("Time", style="yellow", width=8)
        activity_table.add_column("Event", style="magenta", width=12)
        activity_table.add_column("Tool", style="green", width=8)
        
        recent_events = stats.get('recent_events', [])
        for event in recent_events[:8]:  # Show last 8 events
            event_time = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
            time_str = event_time.strftime("%H:%M:%S")
            activity_table.add_row(
                time_str,
                event.event_type[:12],
                event.tool_name[:8] if event.tool_name else "-"
            )
        
        layout["right"].update(activity_table)
        
        # Footer with controls
        footer_text = "Press [bold red]Ctrl+C[/bold red] to exit • Refresh rate: {:.1f}s • Database: {}".format(
            self.refresh_rate,
            "SQLite" if "sqlite" in str(self.storage.database_url) else "PostgreSQL"
        )
        footer_panel = Panel(Align.center(footer_text), style="dim")
        layout["footer"].update(footer_panel)
        
        return layout

@app.command("live")
def monitor_live(
    db_url: Optional[str] = typer.Option(None, "--db", help="Database URL to monitor"),
    refresh_rate: float = typer.Option(1.0, "--refresh", "-r", help="Refresh rate in seconds"),
    filter_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by event type")
):
    """📊 Live event monitoring dashboard.
    
    Example:
        ```bash
        # Basic live monitoring
        claude-hooks monitor live
        
        # Fast refresh rate  
        claude-hooks monitor live --refresh 0.5
        
        # Monitor PostgreSQL database
        claude-hooks monitor live --db "postgresql+asyncpg://user:pass@localhost:5432/claude_events"
        
        # Filter specific event types
        claude-hooks monitor live --type PreToolUse
        ```
    """
    async def monitor_async():
        monitor = EventMonitor(db_url, refresh_rate)
        
        try:
            await monitor.storage.initialize()
            console.print("🚀 Starting live monitoring... Press Ctrl+C to exit")
            
            with Live(console=console, refresh_per_second=4) as live:
                while True:
                    try:
                        stats = await monitor.get_live_stats()
                        dashboard = monitor.create_dashboard(stats)
                        live.update(dashboard)
                        await asyncio.sleep(refresh_rate)
                    except KeyboardInterrupt:
                        break
                    
        except Exception as e:
            console.print(f"❌ Monitoring failed: {e}")
            raise typer.Exit(1)
        finally:
            await monitor.storage.close()
            console.print("\n✅ Monitoring stopped")
    
    asyncio.run(monitor_async())

@app.command("tail")
def tail_events(
    db_url: Optional[str] = typer.Option(None, "--db", help="Database URL"),
    follow: bool = typer.Option(True, "--follow", "-f", help="Follow new events"),
    lines: int = typer.Option(20, "--lines", "-n", help="Number of recent events to show initially"),
    event_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by event type")
):
    """📜 Tail recent events (like tail -f).
    
    Example:
        ```bash
        # Follow all new events
        claude-hooks monitor tail
        
        # Show last 50 events and follow
        claude-hooks monitor tail --lines 50
        
        # Only show Bash tool events
        claude-hooks monitor tail --type PreToolUse
        ```
    """
    async def tail_async():
        storage = AsyncStorageManager(db_url)
        await storage.initialize()
        
        try:
            # Show initial events
            events = await storage.get_events(event_type=event_type, limit=lines)
            
            console.print(f"📜 [bold blue]Recent Events (last {len(events)})[/bold blue]\n")
            
            for event in reversed(events):  # Show chronologically
                timestamp = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
                time_str = timestamp.strftime("%H:%M:%S")
                
                details = ""
                if event.tool_name and event.tool_input:
                    if 'command' in event.tool_input:
                        details = f" - {event.tool_input['command'][:50]}..."
                
                color = {
                    'PreToolUse': 'yellow',
                    'PostToolUse': 'green', 
                    'Notification': 'blue',
                    'Stop': 'red'
                }.get(event.event_type, 'white')
                
                console.print(f"[dim]{time_str}[/dim] [{color}]{event.event_type}[/{color}] {event.tool_name or ''}{details}")
            
            if not follow:
                return
                
            console.print(f"\n🔍 [dim]Following new events... Press Ctrl+C to exit[/dim]")
            
            # Track last seen event for following
            last_timestamp = events[0].timestamp if events else 0
            
            while True:
                await asyncio.sleep(1)
                
                # Get events newer than last seen
                new_events = await storage.get_events(limit=100)
                
                for event in reversed(new_events):
                    if event.timestamp > last_timestamp:
                        timestamp = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
                        time_str = timestamp.strftime("%H:%M:%S")
                        
                        details = ""
                        if event.tool_name and event.tool_input:
                            if 'command' in event.tool_input:
                                details = f" - {event.tool_input['command'][:50]}..."
                        
                        color = {
                            'PreToolUse': 'yellow',
                            'PostToolUse': 'green',
                            'Notification': 'blue', 
                            'Stop': 'red'
                        }.get(event.event_type, 'white')
                        
                        console.print(f"[dim]{time_str}[/dim] [{color}]{event.event_type}[/{color}] {event.tool_name or ''}{details}")
                        last_timestamp = event.timestamp
                        
        except KeyboardInterrupt:
            console.print("\n✅ Tail stopped")
        finally:
            await storage.close()
    
    asyncio.run(tail_async())

@app.command("alerts")
def setup_alerts(
    db_url: Optional[str] = typer.Option(None, "--db", help="Database URL"),
    error_threshold: int = typer.Option(5, "--errors", help="Alert after N consecutive errors"),
    rate_threshold: float = typer.Option(100.0, "--rate", help="Alert if events/minute exceeds threshold"),
    webhook_url: Optional[str] = typer.Option(None, "--webhook", help="Webhook URL for alerts")
):
    """🚨 Setup monitoring alerts.
    
    Example:
        ```bash
        # Basic error monitoring
        claude-hooks monitor alerts --errors 3
        
        # Rate-based alerts
        claude-hooks monitor alerts --rate 150 --webhook https://hooks.slack.com/...
        ```
    """
    console.print("🚨 [bold blue]Alert monitoring not yet implemented[/bold blue]")
    console.print("This feature will include:")
    console.print("• Error rate monitoring")
    console.print("• Performance threshold alerts")  
    console.print("• Webhook notifications")
    console.print("• Email/Slack integration")
```

### Configuration Management

```python
# src/claude_hooks/core/config.py
from pydantic import BaseSettings, Field, validator
from typing import Optional, List, Dict, Any
from pathlib import Path
import os

class DatabaseConfig(BaseSettings):
    """Database connection configuration."""
    
    # Database URL (SQLite or PostgreSQL)
    url: str = Field(
        "sqlite+aiosqlite:///claude_events.db",
        env="CLAUDE_HOOKS_DATABASE_URL",
        description="Database connection URL"
    )
    
    # Connection pool settings (PostgreSQL only)
    pool_size: int = Field(10, env="CLAUDE_HOOKS_POOL_SIZE")
    max_overflow: int = Field(20, env="CLAUDE_HOOKS_MAX_OVERFLOW")
    pool_timeout: int = Field(30, env="CLAUDE_HOOKS_POOL_TIMEOUT")
    pool_recycle: int = Field(3600, env="CLAUDE_HOOKS_POOL_RECYCLE")
    
    # Query settings
    echo_sql: bool = Field(False, env="CLAUDE_HOOKS_ECHO_SQL")
    
    @validator('url')
    def validate_url(cls, v):
        """Validate database URL format."""
        if not (v.startswith('sqlite+aiosqlite://') or v.startswith('postgresql+asyncpg://')):
            raise ValueError("Database URL must use sqlite+aiosqlite:// or postgresql+asyncpg://")
        return v
    
    class Config:
        env_prefix = "CLAUDE_HOOKS_"

class LoggingConfig(BaseSettings):
    """Logging configuration."""
    
    level: str = Field("INFO", env="CLAUDE_HOOKS_LOG_LEVEL")
    format: str = Field("json", env="CLAUDE_HOOKS_LOG_FORMAT")  # json or text
    file: Optional[Path] = Field(None, env="CLAUDE_HOOKS_LOG_FILE")
    max_size: int = Field(10 * 1024 * 1024, env="CLAUDE_HOOKS_LOG_MAX_SIZE")  # 10MB
    backup_count: int = Field(5, env="CLAUDE_HOOKS_LOG_BACKUP_COUNT")
    
    class Config:
        env_prefix = "CLAUDE_HOOKS_"

class HooksConfig(BaseSettings):
    """Hooks behavior configuration."""
    
    # Default timeout for hook commands
    timeout: int = Field(60, env="CLAUDE_HOOKS_TIMEOUT")
    
    # Retry behavior
    max_retries: int = Field(3, env="CLAUDE_HOOKS_MAX_RETRIES")
    retry_delay: float = Field(1.0, env="CLAUDE_HOOKS_RETRY_DELAY")
    
    # Event filtering
    exclude_events: List[str] = Field([], env="CLAUDE_HOOKS_EXCLUDE_EVENTS")
    include_events: List[str] = Field([], env="CLAUDE_HOOKS_INCLUDE_EVENTS")
    
    class Config:
        env_prefix = "CLAUDE_HOOKS_"

class FrameworkConfig(BaseSettings):
    """Main framework configuration."""
    
    # Sub-configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    hooks: HooksConfig = Field(default_factory=HooksConfig)
    
    # Framework settings
    config_file: Path = Field(
        Path(".claude/settings.json"),
        env="CLAUDE_HOOKS_CONFIG_FILE"
    )
    
    # Feature flags
    enable_monitoring: bool = Field(True, env="CLAUDE_HOOKS_ENABLE_MONITORING")
    enable_metrics: bool = Field(True, env="CLAUDE_HOOKS_ENABLE_METRICS")
    enable_export: bool = Field(True, env="CLAUDE_HOOKS_ENABLE_EXPORT")
    
    # Performance settings
    batch_size: int = Field(100, env="CLAUDE_HOOKS_BATCH_SIZE")
    max_memory_mb: int = Field(512, env="CLAUDE_HOOKS_MAX_MEMORY_MB")
    
    @classmethod
    def load_from_file(cls, config_file: Optional[Path] = None) -> "FrameworkConfig":
        """Load configuration from file and environment.
        
        Args:
            config_file: Optional path to configuration file.
            
        Returns:
            Loaded configuration instance.
            
        Example:
            ```python
            config = FrameworkConfig.load_from_file(Path("config.yaml"))
            print(f"Database URL: {config.database.url}")
            ```
        """
        config_data = {}
        
        if config_file and config_file.exists():
            import json
            import yaml
            
            try:
                with open(config_file, 'r') as f:
                    if config_file.suffix.lower() in ['.yaml', '.yml']:
                        config_data = yaml.safe_load(f)
                    else:
                        config_data = json.load(f)
            except Exception as e:
                import structlog
                logger = structlog.get_logger()
                logger.warning("Failed to load config file", 
                             file=str(config_file), error=str(e))
        
        return cls(**config_data)
    
    def save_to_file(self, config_file: Path, format: str = "json") -> None:
        """Save configuration to file.
        
        Args:
            config_file: Path to save configuration.
            format: File format - 'json' or 'yaml'.
            
        Example:
            ```python
            config = FrameworkConfig()
            config.save_to_file(Path("config.json"), format="json")
            ```
        """
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        data = self.dict()
        
        with open(config_file, 'w') as f:
            if format.lower() == 'yaml':
                import yaml
                yaml.dump(data, f, default_flow_style=False)
            else:
                import json
                json.dump(data, f, indent=2, default=str)
    
    class Config:
        env_prefix = "CLAUDE_HOOKS_"
        env_nested_delimiter = "_"

def get_config(config_file: Optional[Path] = None) -> FrameworkConfig:
    """Get framework configuration.
    
    Args:
        config_file: Optional configuration file path.
        
    Returns:
        Framework configuration instance.
        
    Example:
        ```python
        config = get_config()
        storage = AsyncStorageManager(config.database.url)
        ```
    """
    return FrameworkConfig.load_from_file(config_file)
```

### Structured Logging Utilities

```python
# src/claude_hooks/utils/logging.py
import sys
import logging.config
from pathlib import Path
from typing import Optional
import structlog
from structlog.types import Processor
from claude_hooks.core.config import LoggingConfig

def configure_logging(config: Optional[LoggingConfig] = None) -> None:
    """Configure structured logging with structlog.
    
    Args:
        config: Logging configuration. Uses defaults if None.
        
    Example:
        ```python
        from claude_hooks.utils.logging import configure_logging
        from claude_hooks.core.config import LoggingConfig
        
        config = LoggingConfig(level="DEBUG", format="json")
        configure_logging(config)
        
        logger = structlog.get_logger()
        logger.info("Application started", version="1.0.0")
        ```
    """
    if config is None:
        config = LoggingConfig()
    
    # Configure processors
    processors: list[Processor] = [
        structlog.stdlib.filter_by_level,
        structlog.contextvars.merge_contextvars,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    # Add appropriate formatter
    if config.format.lower() == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))
    
    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        context_class=dict,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    handlers = ["console"]
    if config.file:
        handlers.append("file")
    
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "json": {
                "()": structlog.stdlib.ProcessorFormatter,
                "processor": structlog.processors.JSONRenderer(),
            },
            "console": {
                "()": structlog.stdlib.ProcessorFormatter,
                "processor": structlog.dev.ConsoleRenderer(colors=True),
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": config.level,
                "formatter": "console" if config.format != "json" else "json",
                "stream": sys.stdout,
            },
        },
        "root": {
            "level": config.level,
            "handlers": handlers,
        },
        "loggers": {
            "claude_hooks": {
                "level": config.level,
                "propagate": True,
            },
            # Suppress verbose library logs
            "sqlalchemy.engine": {
                "level": "WARNING" if not config.echo_sql else "INFO",
            },
            "aiosqlite": {
                "level": "WARNING",
            },
            "asyncpg": {
                "level": "WARNING", 
            },
        },
    }
    
    # Add file handler if configured
    if config.file:
        config.file.parent.mkdir(parents=True, exist_ok=True)
        logging_config["handlers"]["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "level": config.level,
            "formatter": "json",
            "filename": str(config.file),
            "maxBytes": config.max_size,
            "backupCount": config.backup_count,
        }
    
    logging.config.dictConfig(logging_config)

def get_logger(name: str = "claude_hooks") -> structlog.BoundLogger:
    """Get a structured logger instance.
    
    Args:
        name: Logger name (defaults to 'claude_hooks').
        
    Returns:
        Structured logger instance.
        
    Example:
        ```python
        from claude_hooks.utils.logging import get_logger
        
        logger = get_logger("my_module")
        logger.info("Processing event", 
                   event_type="PreToolUse", 
                   tool_name="Bash")
        ```
    """
    return structlog.get_logger(name)

class LoggerMixin:
    """Mixin class to add structured logging to any class.
    
    Example:
        ```python
        from claude_hooks.utils.logging import LoggerMixin
        
        class EventProcessor(LoggerMixin):
            def process_event(self, event):
                self.logger.info("Processing event", event_id=event.id)
                # ... processing logic ...
                self.logger.info("Event processed successfully")
        ```
    """
    
    @property
    def logger(self) -> structlog.BoundLogger:
        """Get logger for this class."""
        if not hasattr(self, '_logger'):
            self._logger = get_logger(self.__class__.__name__)
        return self._logger
```

### Async Testing Infrastructure

```python
# tests/conftest.py
import pytest
import asyncio
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock
from claude_hooks.core.storage import AsyncStorageManager
from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload, PostToolUsePayload
from claude_hooks.core.config import FrameworkConfig

@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Session-scoped event loop for async tests."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()

@pytest.fixture
async def sqlite_storage() -> AsyncGenerator[AsyncStorageManager, None]:
    """Test storage with in-memory SQLite database.
    
    Example:
        ```python
        async def test_store_event(sqlite_storage):
            event = create_test_event()
            await sqlite_storage.store_event(event)
            events = await sqlite_storage.get_events(limit=1)
            assert len(events) == 1
        ```
    """
    storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
    await storage.initialize()
    yield storage
    await storage.close()

@pytest.fixture
async def postgres_storage() -> AsyncGenerator[AsyncStorageManager, None]:
    """Test storage with PostgreSQL database (requires running instance).
    
    Note: This fixture is marked with pytest.mark.postgres and will be
    skipped unless PostgreSQL test database is available.
    """
    pytest.importorskip("asyncpg")
    
    # Use test database
    db_url = "postgresql+asyncpg://test:test@localhost:5432/test_claude_hooks"
    storage = AsyncStorageManager(db_url)
    
    try:
        await storage.initialize()
        
        # Clean up any existing test data
        async with storage.get_session() as session:
            from claude_hooks.core.models import ClaudeEventModel, SessionModel
            await session.execute(f"DELETE FROM {ClaudeEventModel.__tablename__}")
            await session.execute(f"DELETE FROM {SessionModel.__tablename__}")
            await session.commit()
        
        yield storage
        
    except Exception:
        pytest.skip("PostgreSQL test database not available")
    finally:
        await storage.close()

@pytest.fixture
def sample_payloads() -> dict:
    """Sample event payloads for testing.
    
    Example:
        ```python
        def test_payload_validation(sample_payloads):
            payload_data = sample_payloads["PreToolUse"]
            payload = PreToolUsePayload(**payload_data)
            assert payload.tool_name == "Bash"
        ```
    """
    return {
        "PreToolUse": {
            "session_id": "test_session_123",
            "transcript_path": "/tmp/test_transcript.jsonl",
            "cwd": "/tmp/test_project",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {
                "command": "ls -la",
                "description": "List files in detail"
            }
        },
        "PostToolUse": {
            "session_id": "test_session_123",
            "transcript_path": "/tmp/test_transcript.jsonl",
            "cwd": "/tmp/test_project", 
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {
                "command": "ls -la",
                "description": "List files in detail"
            },
            "tool_response": {
                "stdout": "total 4\ndrwxr-xr-x 2 user user 4096 Jan 1 12:00 .",
                "stderr": "",
                "exit_code": 0
            }
        },
        "Notification": {
            "session_id": "test_session_123",
            "transcript_path": "/tmp/test_transcript.jsonl",
            "cwd": "/tmp/test_project",
            "hook_event_name": "Notification",
            "message": "Claude Code is ready for your input",
            "title": "Claude Code"
        }
    }

@pytest.fixture
def test_events(sample_payloads) -> list[ClaudeEvent]:
    """Create test event objects.
    
    Example:
        ```python
        async def test_bulk_storage(sqlite_storage, test_events):
            for event in test_events:
                await sqlite_storage.store_event(event)
            
            events = await sqlite_storage.get_events(limit=10)
            assert len(events) == len(test_events)
        ```
    """
    events = []
    
    # Create PreToolUse event
    pre_payload = PreToolUsePayload(**sample_payloads["PreToolUse"])
    pre_event = ClaudeEvent(
        event_id="test_pre_001",
        timestamp=1234567890.0,
        event_type="PreToolUse",
        payload=pre_payload,
        raw_payload=sample_payloads["PreToolUse"]
    )
    events.append(pre_event)
    
    # Create PostToolUse event  
    post_payload = PostToolUsePayload(**sample_payloads["PostToolUse"])
    post_event = ClaudeEvent(
        event_id="test_post_001",
        timestamp=1234567891.0,
        event_type="PostToolUse", 
        payload=post_payload,
        raw_payload=sample_payloads["PostToolUse"]
    )
    events.append(post_event)
    
    return events

@pytest.fixture
def temp_config_file() -> Generator[Path, None, None]:
    """Create temporary configuration file for testing.
    
    Example:
        ```python
        def test_config_loading(temp_config_file):
            config = FrameworkConfig.load_from_file(temp_config_file)
            assert config.database.url == "sqlite+aiosqlite:///test.db"
        ```
    """
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        config_data = {
            "database": {
                "url": "sqlite+aiosqlite:///test.db"
            },
            "logging": {
                "level": "DEBUG",
                "format": "text"
            }
        }
        import json
        json.dump(config_data, f)
        f.flush()
        
        config_path = Path(f.name)
        yield config_path
        
        # Cleanup
        if config_path.exists():
            config_path.unlink()

@pytest.fixture
def mock_claude_stdin(monkeypatch) -> AsyncMock:
    """Mock stdin for testing CLI commands called by Claude.
    
    Example:
        ```python
        def test_capture_command(mock_claude_stdin, sample_payloads):
            mock_claude_stdin.read.return_value = json.dumps(sample_payloads["PreToolUse"])
            
            # Test CLI command that reads from stdin
            result = cli_runner.invoke(capture_pre_tool_use)
            assert result.exit_code == 0
        ```
    """
    mock_stdin = AsyncMock()
    monkeypatch.setattr('sys.stdin', mock_stdin)
    return mock_stdin

# Pytest markers for different test categories
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line("markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')")
    config.addinivalue_line("markers", "postgres: marks tests as requiring PostgreSQL")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
```

### Async Unit Tests

```python
# tests/unit/test_storage.py
import pytest
import asyncio
from datetime import datetime
from claude_hooks.core.storage import AsyncStorageManager
from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload

@pytest.mark.asyncio
async def test_storage_initialization(sqlite_storage):
    """Test database initialization."""
    # Storage should be initialized by fixture
    stats = await sqlite_storage.get_overall_stats()
    assert stats['total_events'] == 0
    assert stats['total_sessions'] == 0

@pytest.mark.asyncio
async def test_store_and_retrieve_event(sqlite_storage, test_events):
    """Test storing and retrieving events."""
    event = test_events[0]
    
    # Store event
    await sqlite_storage.store_event(event)
    
    # Retrieve events
    events = await sqlite_storage.get_events(limit=10)
    assert len(events) == 1
    
    stored_event = events[0]
    assert stored_event.event_id == event.event_id
    assert stored_event.event_type == event.event_type
    assert stored_event.tool_name == event.payload.tool_name

@pytest.mark.asyncio
async def test_session_tracking(sqlite_storage, sample_payloads):
    """Test session creation and tracking."""
    # Create multiple events for same session
    session_id = "test_session_456"
    
    for i in range(3):
        payload_data = {**sample_payloads["PreToolUse"], "session_id": session_id}
        payload = PreToolUsePayload(**payload_data)
        event = ClaudeEvent(
            event_id=f"test_{i}",
            timestamp=1234567890.0 + i,
            event_type="PreToolUse",
            payload=payload,
            raw_payload=payload_data
        )
        await sqlite_storage.store_event(event)
    
    # Check session stats
    stats = await sqlite_storage.get_session_stats(session_id)
    assert stats is not None
    assert stats['event_count'] == 3
    assert stats['session_id'] == session_id

@pytest.mark.asyncio
async def test_event_filtering(sqlite_storage, test_events):
    """Test event filtering by type and tool."""
    # Store multiple events
    for event in test_events:
        await sqlite_storage.store_event(event)
    
    # Filter by event type
    pre_events = await sqlite_storage.get_events(event_type="PreToolUse")
    assert len(pre_events) == 1
    assert pre_events[0].event_type == "PreToolUse"
    
    # Filter by tool name
    bash_events = await sqlite_storage.get_events(tool_name="Bash")
    assert len(bash_events) == 2  # Both test events use Bash tool

@pytest.mark.asyncio
async def test_overall_stats(sqlite_storage, test_events):
    """Test overall statistics calculation."""
    # Store test events
    for event in test_events:
        await sqlite_storage.store_event(event)
    
    stats = await sqlite_storage.get_overall_stats()
    assert stats['total_events'] == 2
    assert stats['total_sessions'] == 1
    assert stats['pre_tool_use_count'] == 1
    assert stats['post_tool_use_count'] == 1

@pytest.mark.postgres
@pytest.mark.asyncio
async def test_postgres_storage(postgres_storage, test_events):
    """Test PostgreSQL storage operations."""
    # This test requires PostgreSQL to be running
    event = test_events[0]
    
    await postgres_storage.store_event(event)
    
    events = await postgres_storage.get_events(limit=1)
    assert len(events) == 1
    assert events[0].event_id == event.event_id

@pytest.mark.asyncio
async def test_concurrent_writes(sqlite_storage, sample_payloads):
    """Test concurrent event writes."""
    async def store_event(event_id: str):
        payload_data = {**sample_payloads["PreToolUse"], "session_id": f"session_{event_id}"}
        payload = PreToolUsePayload(**payload_data)
        event = ClaudeEvent(
            event_id=event_id,
            timestamp=1234567890.0,
            event_type="PreToolUse",
            payload=payload,
            raw_payload=payload_data
        )
        await sqlite_storage.store_event(event)
    
    # Store 10 events concurrently
    tasks = [store_event(f"concurrent_{i}") for i in range(10)]
    await asyncio.gather(*tasks)
    
    # Verify all events were stored
    events = await sqlite_storage.get_events(limit=20)
    assert len(events) == 10

# tests/unit/test_events.py
import pytest
from claude_hooks.core.events import PreToolUsePayload, PostToolUsePayload, ClaudeEvent
from claude_hooks.utils.json_utils import parse_event_payload
from pydantic import ValidationError

def test_pretooluse_payload_validation(sample_payloads):
    """Test PreToolUse payload validation."""
    data = sample_payloads["PreToolUse"]
    payload = PreToolUsePayload(**data)
    
    assert payload.session_id == "test_session_123"
    assert payload.tool_name == "Bash"
    assert payload.tool_input["command"] == "ls -la"

def test_invalid_payload_validation():
    """Test payload validation with missing fields."""
    with pytest.raises(ValidationError):
        PreToolUsePayload(
            session_id="test",
            # Missing required fields
        )

def test_event_creation(sample_payloads):
    """Test ClaudeEvent creation."""
    payload = PreToolUsePayload(**sample_payloads["PreToolUse"])
    event = ClaudeEvent(
        event_type="PreToolUse",
        payload=payload,
        raw_payload=sample_payloads["PreToolUse"]
    )
    
    assert event.event_type == "PreToolUse"
    assert event.event_id.startswith("evt_")
    assert event.timestamp > 0

def test_parse_event_payload(sample_payloads):
    """Test JSON payload parsing."""
    payload = parse_event_payload("PreToolUse", sample_payloads["PreToolUse"])
    assert isinstance(payload, PreToolUsePayload)
    assert payload.tool_name == "Bash"
    
    payload = parse_event_payload("PostToolUse", sample_payloads["PostToolUse"])
    assert isinstance(payload, PostToolUsePayload)
    assert payload.tool_response["exit_code"] == 0
```
