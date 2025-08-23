# Claude Hooks Framework - Implementation Plan

**Document Version:** 1.0  
**Date:** August 23, 2025  
**Status:** Ready for Development  
**Timeline:** 12 weeks (4 phases)

---

## Executive Summary

This implementation plan outlines the development of the Claude Hooks Framework, a lightweight Python framework for capturing and analyzing Claude Code lifecycle events. The framework leverages Claude Code's built-in hooks system to provide comprehensive observability into AI-assisted development workflows.

### Key Deliverables
- **Event Capture System**: Async capture of 9 Claude Code lifecycle events
- **Dual Database Support**: SQLite for development, PostgreSQL for production
- **Rich CLI Interface**: Beautiful query, monitoring, and management tools
- **Real-Time Monitoring**: Live dashboards with sub-second updates
- **Production Ready**: Docker, CI/CD, and comprehensive testing

### Success Metrics
- Handle 10,000+ events/hour with <100ms p95 latency
- 85%+ test coverage with async patterns
- <5 minutes from install to first insights
- Support for both individual developers and teams

---

## 1. Project Setup & Foundation

### 1.1 Development Environment

#### Python Environment Setup
```bash
# Install Python 3.11+ with pyenv
pyenv install 3.11.7
pyenv local 3.11.7

# Install UV for fast dependency management (10-100x faster than pip)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment
uv venv
source .venv/bin/activate  # Unix/macOS
# or
.venv\Scripts\activate  # Windows
```

#### Project Structure
```
claude-hooks/
├── src/
│   └── claude_hooks/
│       ├── __init__.py
│       ├── py.typed                    # Type checking marker
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py                 # Main Typer app entry
│       │   ├── capture.py              # Event capture (called by Claude)
│       │   ├── query.py                # Query and analysis
│       │   ├── setup.py                # Configuration setup
│       │   └── monitor.py              # Real-time monitoring
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py               # SQLAlchemy ORM models
│       │   ├── events.py               # Pydantic event schemas
│       │   ├── storage.py              # Async storage manager
│       │   └── config.py               # Configuration management
│       └── utils/
│           ├── __init__.py
│           ├── logging.py              # Structured logging
│           └── json_utils.py           # JSON parsing utilities
├── tests/
│   ├── conftest.py                     # Pytest fixtures
│   ├── unit/
│   │   ├── test_storage.py
│   │   ├── test_events.py
│   │   └── test_capture.py
│   ├── integration/
│   │   ├── test_postgres.py
│   │   └── test_migration.py
│   └── fixtures/
│       └── sample_events.json
├── docs/
│   ├── index.md
│   ├── getting-started.md
│   ├── api/
│   └── examples/
├── scripts/
│   ├── setup_dev.sh
│   └── run_tests.sh
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── release.yml
├── pyproject.toml                      # Project configuration
├── .gitignore
├── .pre-commit-config.yaml
├── README.md
├── LICENSE
└── CHANGELOG.md
```

### 1.2 Dependency Management

#### Core Dependencies (pyproject.toml)
```toml
[build-system]
requires = ["hatchling", "hatch-vcs"]
build-backend = "hatchling.build"

[project]
name = "claude-hooks"
dynamic = ["version"]
description = "Lightweight framework for capturing Claude Code lifecycle events"
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"

dependencies = [
    # Core async framework
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "typer[all]>=0.9.0",
    
    # Async SQLAlchemy stack
    "sqlalchemy[asyncio]>=2.0.0",
    "aiosqlite>=0.19.0",           # SQLite async driver
    "asyncpg>=0.28.0",             # PostgreSQL async driver
    "alembic>=1.13.0",             # Database migrations
    
    # CLI and display
    "rich>=13.0.0",
    "structlog>=23.0.0",
    
    # Data processing
    "pandas>=2.0.0",               # For export functionality
]

[project.optional-dependencies]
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

docs = [
    "mkdocs>=1.5.0",
    "mkdocstrings[python]>=0.22.0",
    "mkdocs-material>=9.0.0",
]

[project.scripts]
claude-hooks = "claude_hooks.cli.main:app"
```

### 1.3 Git Repository Setup

```bash
# Initialize repository
git init
git branch -M main

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
.venv/
venv/
ENV/

# Database
*.db
*.sqlite
*.sqlite3

# IDE
.vscode/
.idea/
*.swp
*.swo

# Testing
.coverage
.pytest_cache/
htmlcov/
.tox/
.nox/

# Build
dist/
build/
*.egg-info/
.eggs/

# Docs
site/
docs/_build/

# Environment
.env
.env.local
EOF

# Initial commit
git add .
git commit -m "Initial project structure for Claude Hooks Framework"
```

### 1.4 Pre-commit Hooks Setup

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-toml
      - id: check-json

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

### 1.5 Code Quality Configuration

#### Ruff Configuration (pyproject.toml)
```toml
[tool.ruff]
target-version = "py311"
line-length = 120
select = [
    "E",   # pycodestyle errors
    "W",   # pycodestyle warnings
    "F",   # pyflakes
    "I",   # isort
    "B",   # flake8-bugbear
    "C4",  # flake8-comprehensions
    "UP",  # pyupgrade
    "ARG", # flake8-unused-arguments
    "SIM", # flake8-simplify
]
ignore = [
    "E501",  # line too long (handled by black)
    "B008",  # do not perform function calls in argument defaults
]

[tool.black]
line-length = 120
target-version = ["py311"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

---

## 2. Phase 1: Core Event System (Weeks 1-4)

### 2.1 Event Models with Pydantic v2

```python
# src/claude_hooks/core/events.py
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, Literal, Union
import time
from uuid import uuid4

class BaseEventPayload(BaseModel):
    """Base payload for all Claude events."""
    model_config = ConfigDict(populate_by_name=True)
    
    session_id: str
    transcript_path: str
    cwd: str = Field(default="", alias="cwd")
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

class SessionStartPayload(BaseEventPayload):
    """SessionStart event payload."""
    source: Literal["startup", "resume", "clear"]

# Union type for all payloads
EventPayload = Union[
    PreToolUsePayload,
    PostToolUsePayload,
    NotificationPayload,
    SessionStartPayload,
    # ... other event types
]

class ClaudeEvent(BaseModel):
    """Stored Claude event with metadata."""
    model_config = ConfigDict(populate_by_name=True)
    
    event_id: str = Field(default_factory=lambda: f"evt_{uuid4().hex[:12]}")
    timestamp: float = Field(default_factory=time.time)
    event_type: str
    payload: EventPayload
    raw_payload: Dict[str, Any]
```

### 2.2 SQLAlchemy v2 Models with Async Support

```python
# src/claude_hooks/core/models.py
from sqlalchemy import JSON, Boolean, Float, Integer, String, DateTime, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional

class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""
    pass

class ClaudeEventModel(Base):
    """SQLAlchemy model for Claude events."""
    __tablename__ = "claude_events"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    
    # Core fields
    timestamp: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    
    # Common fields
    transcript_path: Mapped[Optional[str]] = mapped_column(String(500))
    cwd: Mapped[Optional[str]] = mapped_column(String(500))
    hook_event_name: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Tool-specific fields
    tool_name: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    tool_input: Mapped[Optional[dict]] = mapped_column(JSON)
    tool_response: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Notification fields
    notification_message: Mapped[Optional[str]] = mapped_column(String(1000))
    notification_title: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Metadata
    raw_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_session_time', 'session_id', 'timestamp'),
        Index('idx_type_session', 'event_type', 'session_id'),
    )

class SessionModel(Base):
    """SQLAlchemy model for session tracking."""
    __tablename__ = "sessions"
    
    session_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    first_event_time: Mapped[Optional[float]] = mapped_column(Float)
    last_event_time: Mapped[Optional[float]] = mapped_column(Float)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    project_path: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
```

### 2.3 Async Storage Manager

```python
# src/claude_hooks/core/storage.py
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import (
    AsyncSession, 
    AsyncEngine, 
    create_async_engine,
    async_sessionmaker
)
from sqlalchemy import select, func, and_, or_
import structlog

from claude_hooks.core.models import Base, ClaudeEventModel, SessionModel
from claude_hooks.core.events import ClaudeEvent

logger = structlog.get_logger()

class AsyncStorageManager:
    """Async storage manager for Claude events."""
    
    def __init__(self, database_url: Optional[str] = None):
        """Initialize storage manager.
        
        Args:
            database_url: Database URL (SQLite or PostgreSQL).
                         Defaults to "sqlite+aiosqlite:///claude_events.db"
        """
        self.database_url = database_url or "sqlite+aiosqlite:///claude_events.db"
        self.engine: Optional[AsyncEngine] = None
        self.async_session: Optional[async_sessionmaker[AsyncSession]] = None
        
    async def initialize(self) -> None:
        """Initialize database connection and create tables."""
        # Create async engine
        self.engine = create_async_engine(
            self.database_url,
            echo=False,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,  # Verify connections
        )
        
        # Create session factory
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        # Create tables
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("Database initialized", url=self.database_url)
    
    @asynccontextmanager
    async def get_session(self):
        """Get database session context manager."""
        if not self.async_session:
            raise RuntimeError("Storage not initialized. Call initialize() first.")
            
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    async def store_event(self, event: ClaudeEvent) -> None:
        """Store a Claude event in the database."""
        async with self.get_session() as session:
            # Create ORM model from Pydantic model
            payload_dict = event.payload.model_dump()
            
            event_model = ClaudeEventModel(
                event_id=event.event_id,
                timestamp=event.timestamp,
                event_type=event.event_type,
                session_id=payload_dict["session_id"],
                transcript_path=payload_dict.get("transcript_path"),
                cwd=payload_dict.get("cwd"),
                hook_event_name=payload_dict.get("hook_event_name"),
                tool_name=payload_dict.get("tool_name"),
                tool_input=payload_dict.get("tool_input"),
                tool_response=payload_dict.get("tool_response"),
                notification_message=payload_dict.get("message"),
                notification_title=payload_dict.get("title"),
                raw_payload=event.raw_payload
            )
            
            session.add(event_model)
            
            # Update session tracking
            session_id = payload_dict["session_id"]
            stmt = select(SessionModel).where(SessionModel.session_id == session_id)
            result = await session.execute(stmt)
            session_model = result.scalar_one_or_none()
            
            if session_model:
                session_model.last_event_time = event.timestamp
                session_model.event_count += 1
            else:
                session_model = SessionModel(
                    session_id=session_id,
                    first_event_time=event.timestamp,
                    last_event_time=event.timestamp,
                    event_count=1,
                    project_path=payload_dict.get("cwd")
                )
                session.add(session_model)
            
            await session.commit()
            logger.debug("Event stored", event_id=event.event_id)
    
    async def get_events(
        self,
        event_type: Optional[str] = None,
        session_id: Optional[str] = None,
        tool_name: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[ClaudeEventModel]:
        """Query events from the database."""
        async with self.get_session() as session:
            stmt = select(ClaudeEventModel)
            
            # Apply filters
            conditions = []
            if event_type:
                conditions.append(ClaudeEventModel.event_type == event_type)
            if session_id:
                conditions.append(ClaudeEventModel.session_id == session_id)
            if tool_name:
                conditions.append(ClaudeEventModel.tool_name == tool_name)
            
            if conditions:
                stmt = stmt.where(and_(*conditions))
            
            # Order and limit
            stmt = stmt.order_by(ClaudeEventModel.timestamp.desc())
            stmt = stmt.limit(limit).offset(offset)
            
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_overall_stats(self) -> Dict[str, Any]:
        """Get overall statistics."""
        async with self.get_session() as session:
            # Count queries
            total_events = await session.scalar(
                select(func.count()).select_from(ClaudeEventModel)
            )
            total_sessions = await session.scalar(
                select(func.count()).select_from(SessionModel)
            )
            
            # Event type counts
            pre_tool_use_count = await session.scalar(
                select(func.count()).select_from(ClaudeEventModel)
                .where(ClaudeEventModel.event_type == "PreToolUse")
            )
            
            # Top tools
            stmt = (
                select(
                    ClaudeEventModel.tool_name,
                    func.count().label("count")
                )
                .where(ClaudeEventModel.tool_name.isnot(None))
                .group_by(ClaudeEventModel.tool_name)
                .order_by(func.count().desc())
                .limit(5)
            )
            result = await session.execute(stmt)
            top_tools = [(row.tool_name, row.count) for row in result]
            
            return {
                "total_events": total_events or 0,
                "total_sessions": total_sessions or 0,
                "pre_tool_use_count": pre_tool_use_count or 0,
                "top_tools": top_tools
            }
    
    async def close(self) -> None:
        """Close database connection."""
        if self.engine:
            await self.engine.dispose()
```

### 2.4 CLI Capture Commands

```python
# src/claude_hooks/cli/capture.py
import json
import sys
import asyncio
import typer
from typing import Optional
import structlog

from claude_hooks.core.storage import AsyncStorageManager
from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload
from claude_hooks.utils.json_utils import parse_event_payload

logger = structlog.get_logger()
app = typer.Typer(name="capture", help="Event capture commands (called by Claude)")

def read_stdin_json() -> dict:
    """Read and parse JSON data from stdin."""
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

async def _capture_event_async(event_type: str, db_url: Optional[str]) -> None:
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
        storage = AsyncStorageManager(db_url)
        await storage.initialize()
        await storage.store_event(event)
        await storage.close()
        
        logger.info(
            f"{event_type} event captured",
            session_id=payload.session_id,
            event_id=event.event_id
        )
        
    except Exception as e:
        logger.error(f"Failed to capture {event_type} event", error=str(e))
        raise typer.Exit(1)

@app.command("pre-tool-use")
def capture_pre_tool_use(
    db: Optional[str] = typer.Option(None, "--db", help="Database URL")
):
    """Capture PreToolUse events (called by Claude)."""
    asyncio.run(_capture_event_async("PreToolUse", db))

@app.command("post-tool-use")
def capture_post_tool_use(
    db: Optional[str] = typer.Option(None, "--db", help="Database URL")
):
    """Capture PostToolUse events (called by Claude)."""
    asyncio.run(_capture_event_async("PostToolUse", db))

# ... other event commands
```

### 2.5 Unit Testing with pytest-asyncio

```python
# tests/conftest.py
import pytest
import asyncio
from typing import AsyncGenerator
from claude_hooks.core.storage import AsyncStorageManager

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def storage() -> AsyncGenerator[AsyncStorageManager, None]:
    """In-memory SQLite storage for testing."""
    storage = AsyncStorageManager("sqlite+aiosqlite:///:memory:")
    await storage.initialize()
    yield storage
    await storage.close()

# tests/unit/test_storage.py
import pytest
from claude_hooks.core.events import ClaudeEvent, PreToolUsePayload

@pytest.mark.asyncio
async def test_store_and_retrieve_event(storage):
    """Test storing and retrieving events."""
    payload = PreToolUsePayload(
        session_id="test_123",
        transcript_path="/tmp/test.jsonl",
        cwd="/project",
        hook_event_name="PreToolUse",
        tool_name="Bash",
        tool_input={"command": "ls -la"}
    )
    
    event = ClaudeEvent(
        event_type="PreToolUse",
        payload=payload,
        raw_payload=payload.model_dump()
    )
    
    await storage.store_event(event)
    
    events = await storage.get_events(limit=1)
    assert len(events) == 1
    assert events[0].event_id == event.event_id
```

---

## 3. Phase 2: Storage & Query Layer (Weeks 5-7)

### 3.1 PostgreSQL Support

```python
# Database URL examples:
# SQLite: sqlite+aiosqlite:///claude_events.db
# PostgreSQL: postgresql+asyncpg://user:pass@localhost:5432/claude_events

# Connection configuration in config.py
class DatabaseConfig(BaseSettings):
    """Database configuration."""
    model_config = SettingsConfigDict(env_prefix="CLAUDE_HOOKS_")
    
    url: str = Field(
        "sqlite+aiosqlite:///claude_events.db",
        description="Database connection URL"
    )
    pool_size: int = Field(10, description="Connection pool size")
    max_overflow: int = Field(20, description="Max overflow connections")
    pool_timeout: int = Field(30, description="Pool timeout in seconds")
    echo_sql: bool = Field(False, description="Echo SQL statements")
```

### 3.2 Database Migration with Alembic

```bash
# Initialize Alembic
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

### 3.3 Rich CLI Query Interface

```python
# src/claude_hooks/cli/query.py
from rich.console import Console
from rich.table import Table
from rich import box

console = Console()

@app.command("list")
def list_events(
    event_type: Optional[str] = typer.Option(None, "--type", "-t"),
    limit: int = typer.Option(50, "--limit", "-l"),
    db: Optional[str] = typer.Option(None, "--db")
):
    """List captured Claude events."""
    # ... async implementation
    
    table = Table(
        title="📊 Claude Events",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold blue"
    )
    
    table.add_column("Time", style="cyan", width=12)
    table.add_column("Type", style="magenta", width=15)
    table.add_column("Tool", style="green", width=12)
    table.add_column("Session", style="yellow", width=10)
    
    # ... populate and display table
    console.print(table)
```

### 3.4 Data Export Capabilities

```python
@app.command("export")
def export_events(
    output: str = typer.Argument(help="Output file (.json or .csv)"),
    format: str = typer.Option("json", "--format", "-f")
):
    """Export events to JSON or CSV."""
    import pandas as pd
    
    # ... fetch events
    
    if format == "csv":
        df = pd.DataFrame(events)
        df.to_csv(output, index=False)
    else:
        with open(output, 'w') as f:
            json.dump(events, f, indent=2, default=str)
```

---

## 4. Phase 3: Monitoring & Visualization (Weeks 8-10)

### 4.1 Real-Time Monitoring Dashboard

```python
# src/claude_hooks/cli/monitor.py
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel

class EventMonitor:
    """Real-time event monitoring."""
    
    def create_dashboard(self, stats: Dict[str, Any]) -> Layout:
        """Create rich dashboard layout."""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main", ratio=1),
            Layout(name="footer", size=3)
        )
        
        # ... build dashboard components
        return layout

@app.command("live")
def monitor_live(
    refresh_rate: float = typer.Option(1.0, "--refresh", "-r")
):
    """Live event monitoring dashboard."""
    async def monitor_async():
        monitor = EventMonitor()
        
        with Live(console=console, refresh_per_second=4) as live:
            while True:
                stats = await monitor.get_live_stats()
                dashboard = monitor.create_dashboard(stats)
                live.update(dashboard)
                await asyncio.sleep(refresh_rate)
    
    asyncio.run(monitor_async())
```

### 4.2 Performance Benchmarking

```python
# Performance testing script
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

async def benchmark_storage():
    """Benchmark storage performance."""
    storage = AsyncStorageManager()
    await storage.initialize()
    
    # Generate test events
    events = generate_test_events(10000)
    
    # Measure throughput
    start = time.time()
    tasks = [storage.store_event(event) for event in events]
    await asyncio.gather(*tasks)
    duration = time.time() - start
    
    throughput = len(events) / duration
    print(f"Throughput: {throughput:.2f} events/second")
    
    # Measure query latency
    start = time.time()
    results = await storage.get_events(limit=100)
    latency = (time.time() - start) * 1000
    print(f"Query latency: {latency:.2f}ms")
```

### 4.3 Analytics and Statistics

```python
async def calculate_analytics():
    """Calculate advanced analytics."""
    stats = {
        "hourly_distribution": await get_hourly_distribution(),
        "tool_usage_trends": await get_tool_trends(),
        "session_durations": await get_session_durations(),
        "error_rates": await calculate_error_rates(),
        "performance_metrics": await get_performance_metrics()
    }
    return stats
```

---

## 5. Phase 4: Production Readiness (Weeks 11-12)

### 5.1 Docker Configuration

```dockerfile
# Dockerfile
FROM python:3.11-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install UV for fast dependency installation
RUN pip install uv

# Copy requirements
WORKDIR /app
COPY pyproject.toml .
COPY src/ src/

# Install dependencies
RUN uv pip install --system .

# Runtime stage
FROM python:3.11-slim

# Copy installed packages
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /app /app

WORKDIR /app

# Create non-root user
RUN useradd -m -u 1000 claude && chown -R claude:claude /app
USER claude

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD claude-hooks query stats || exit 1

ENTRYPOINT ["claude-hooks"]
```

### 5.2 CI/CD Pipeline with GitHub Actions

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_claude_hooks
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Install UV
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      
      - name: Install dependencies
        run: |
          uv venv
          uv pip install -e ".[dev]"
      
      - name: Run linting
        run: |
          ruff check .
          black --check .
          mypy src/
      
      - name: Run tests
        run: |
          pytest tests/ --cov=claude_hooks --cov-report=xml
        env:
          DATABASE_URL: postgresql+asyncpg://postgres:test@localhost:5432/test_claude_hooks
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

### 5.3 Documentation with MkDocs

```yaml
# mkdocs.yml
site_name: Claude Hooks Framework
site_description: Capture and analyze Claude Code lifecycle events
theme:
  name: material
  features:
    - navigation.sections
    - navigation.expand
    - toc.integrate

plugins:
  - search
  - mkdocstrings:
      handlers:
        python:
          options:
            show_source: true

nav:
  - Home: index.md
  - Getting Started:
      - Installation: getting-started/installation.md
      - Quick Start: getting-started/quickstart.md
      - Configuration: getting-started/configuration.md
  - User Guide:
      - Event Capture: guide/capture.md
      - Querying Data: guide/query.md
      - Monitoring: guide/monitoring.md
      - Export: guide/export.md
  - API Reference:
      - Events: api/events.md
      - Storage: api/storage.md
      - CLI: api/cli.md
  - Development:
      - Contributing: dev/contributing.md
      - Testing: dev/testing.md
      - Architecture: dev/architecture.md
```

### 5.4 Security Hardening

```python
# Security measures
class SecurityConfig:
    """Security configuration."""
    
    # Input validation
    MAX_PAYLOAD_SIZE = 1024 * 1024  # 1MB
    ALLOWED_EVENT_TYPES = [
        "PreToolUse", "PostToolUse", "Notification",
        "Stop", "SessionStart", "SessionEnd"
    ]
    
    # Rate limiting
    MAX_EVENTS_PER_MINUTE = 1000
    MAX_QUERIES_PER_MINUTE = 100
    
    # Database security
    REQUIRE_SSL_FOR_POSTGRES = True
    ENCRYPT_SENSITIVE_FIELDS = True
    
    # API security (future)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    API_KEY_HEADER = "X-API-Key"
```

### 5.5 Performance Optimization

```python
# Performance optimizations
class PerformanceOptimizations:
    """Performance tuning configurations."""
    
    # Batching
    BATCH_SIZE = 100
    BATCH_TIMEOUT_MS = 100
    
    # Caching
    ENABLE_QUERY_CACHE = True
    CACHE_TTL_SECONDS = 300
    
    # Connection pooling
    DB_POOL_SIZE = 20
    DB_MAX_OVERFLOW = 40
    DB_POOL_TIMEOUT = 30
    
    # Async concurrency
    MAX_CONCURRENT_WRITES = 50
    MAX_CONCURRENT_READS = 100
```

---

## 6. Testing Strategy

### 6.1 Testing Pyramid

```
         /\
        /E2E\       (5%) - End-to-end tests
       /------\
      /  Integ \    (15%) - Integration tests
     /----------\
    /    Unit    \  (80%) - Unit tests
   /--------------\
```

### 6.2 Test Categories

#### Unit Tests (80% coverage)
- Event model validation
- Storage operations
- CLI command parsing
- Utility functions
- Configuration loading

#### Integration Tests (15% coverage)
- Database operations (SQLite + PostgreSQL)
- CLI command execution
- Event capture flow
- Migration testing
- Export functionality

#### End-to-End Tests (5% coverage)
- Full capture → store → query flow
- Performance benchmarks
- Multi-database scenarios
- Concurrent operations

### 6.3 Testing Tools

```python
# Test configuration in pyproject.toml
[tool.pytest.ini_options]
minversion = "7.0"
addopts = [
    "--strict-markers",
    "--asyncio-mode=auto",
    "--cov=claude_hooks",
    "--cov-report=term-missing",
    "--cov-report=html",
    "--cov-fail-under=85",
]
testpaths = ["tests"]
markers = [
    "slow: marks tests as slow",
    "postgres: requires PostgreSQL",
    "integration: integration tests",
]
```

---

## 7. Development Best Practices

### 7.1 Code Organization

```python
# Domain-driven design structure
claude_hooks/
├── domain/           # Business logic
│   ├── events/      # Event domain
│   ├── sessions/    # Session domain
│   └── analytics/   # Analytics domain
├── infrastructure/  # Technical implementation
│   ├── database/    # Database layer
│   ├── cli/         # CLI layer
│   └── monitoring/  # Monitoring layer
└── application/     # Application services
    ├── capture/     # Capture service
    ├── query/       # Query service
    └── export/      # Export service
```

### 7.2 Type Safety

```python
# Comprehensive type hints
from typing import TypeVar, Protocol, runtime_checkable

T = TypeVar("T")

@runtime_checkable
class EventStore(Protocol):
    """Protocol for event storage."""
    
    async def store(self, event: ClaudeEvent) -> None: ...
    async def retrieve(self, event_id: str) -> Optional[ClaudeEvent]: ...
    async def query(self, **filters) -> List[ClaudeEvent]: ...
```

### 7.3 Error Handling

```python
# Custom exceptions
class ClaudeHooksError(Exception):
    """Base exception for Claude Hooks."""
    pass

class StorageError(ClaudeHooksError):
    """Storage-related errors."""
    pass

class ValidationError(ClaudeHooksError):
    """Validation errors."""
    pass

# Error handling pattern
async def safe_operation():
    """Example of safe operation with retry."""
    max_retries = 3
    retry_delay = 1.0
    
    for attempt in range(max_retries):
        try:
            return await risky_operation()
        except TransientError as e:
            if attempt == max_retries - 1:
                raise
            logger.warning(f"Retry {attempt + 1}/{max_retries}", error=str(e))
            await asyncio.sleep(retry_delay * (2 ** attempt))
```

### 7.4 Logging Strategy

```python
# Structured logging with context
import structlog

logger = structlog.get_logger()

# Add context
logger = logger.bind(
    session_id="abc123",
    user_id="user456"
)

# Log with structure
logger.info(
    "Event processed",
    event_type="PreToolUse",
    duration_ms=45.2,
    success=True
)
```

---

## 8. Deployment & Operations

### 8.1 Local Development

```bash
# Setup development environment
./scripts/setup_dev.sh

# Run with hot reload
uvicorn claude_hooks.api:app --reload

# Run tests with coverage
pytest --cov --cov-report=html

# Start monitoring dashboard
claude-hooks monitor live --refresh 0.5
```

### 8.2 Docker Deployment

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: claude_events
      POSTGRES_USER: claude
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U claude"]
      interval: 10s
      timeout: 5s
      retries: 5

  claude-hooks:
    build: .
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      DATABASE_URL: postgresql+asyncpg://claude:${DB_PASSWORD}@postgres:5432/claude_events
      LOG_LEVEL: INFO
    volumes:
      - ./data:/app/data
    command: ["monitor", "live"]

volumes:
  postgres_data:
```

### 8.3 Database Management

```bash
# Backup SQLite
sqlite3 claude_events.db ".backup backup.db"

# Backup PostgreSQL
pg_dump -h localhost -U claude claude_events > backup.sql

# Migrate SQLite to PostgreSQL
claude-hooks setup migrate \
  --from "sqlite+aiosqlite:///claude_events.db" \
  --to "postgresql+asyncpg://user:pass@localhost:5432/claude_events"

# Database maintenance
claude-hooks db vacuum
claude-hooks db analyze
claude-hooks db clean --older-than 30d
```

### 8.4 Monitoring & Alerting

```python
# Health checks
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    checks = {
        "database": await check_database(),
        "disk_space": check_disk_space(),
        "memory": check_memory_usage(),
        "event_rate": await check_event_rate()
    }
    
    status = "healthy" if all(checks.values()) else "unhealthy"
    return {"status": status, "checks": checks}

# Metrics collection
class MetricsCollector:
    """Collect and expose metrics."""
    
    def __init__(self):
        self.event_counter = Counter("events_total", "Total events captured")
        self.error_counter = Counter("errors_total", "Total errors")
        self.latency_histogram = Histogram("latency_seconds", "Operation latency")
```

---

## 9. Performance Targets

### 9.1 Key Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Event Capture Latency | <100ms p95 | Time from hook call to storage |
| Query Response Time | <500ms p95 | Database query execution |
| Throughput | 10,000+ events/hour | Events processed per hour |
| Memory Usage | <512MB | Process memory consumption |
| CPU Usage | <30% average | Average CPU utilization |
| Storage Efficiency | <1KB/event | Storage per event |
| Startup Time | <2 seconds | Time to operational |

### 9.2 Optimization Techniques

```python
# Connection pooling
engine = create_async_engine(
    database_url,
    pool_size=20,
    max_overflow=40,
    pool_timeout=30,
    pool_recycle=3600,
    pool_pre_ping=True
)

# Query optimization
# Use indexes effectively
CREATE INDEX idx_events_timestamp ON claude_events(timestamp);
CREATE INDEX idx_events_session ON claude_events(session_id, timestamp);

# Batch operations
async def batch_store_events(events: List[ClaudeEvent]):
    """Store multiple events in a single transaction."""
    async with self.get_session() as session:
        session.add_all([
            ClaudeEventModel(**event.model_dump())
            for event in events
        ])
        await session.commit()

# Caching
from functools import lru_cache

@lru_cache(maxsize=128)
async def get_cached_stats(cache_key: str):
    """Cache frequently accessed statistics."""
    return await calculate_stats()
```

---

## 10. Rollout Plan

### 10.1 Alpha Release (Week 8)
- Core functionality complete
- SQLite support only
- Basic CLI commands
- Internal testing

### 10.2 Beta Release (Week 10)
- PostgreSQL support added
- Monitoring dashboard
- Migration tools
- Community testing

### 10.3 Stable Release (Week 12)
- Full feature set
- Production ready
- Comprehensive documentation
- Performance validated

### 10.4 Post-Release (Ongoing)
- Weekly patches for bugs
- Monthly feature releases
- Quarterly major versions
- Community support

---

## 11. Success Criteria Checklist

### Technical Requirements
- [ ] Capture all 9 Claude Code event types
- [ ] Support SQLite and PostgreSQL
- [ ] Handle 10,000+ events/hour
- [ ] <100ms capture latency (p95)
- [ ] <500ms query latency (p95)
- [ ] 85%+ test coverage
- [ ] Zero critical security issues

### User Experience
- [ ] <5 minutes to first insights
- [ ] One-command setup
- [ ] Beautiful CLI output with Rich
- [ ] Comprehensive documentation
- [ ] Export to JSON/CSV
- [ ] Real-time monitoring dashboard

### Operational
- [ ] Docker containerization
- [ ] CI/CD pipeline
- [ ] Database migration tools
- [ ] Health checks and metrics
- [ ] Structured logging
- [ ] Error recovery mechanisms

---

## 12. Risk Mitigation

### Technical Risks
| Risk | Impact | Mitigation |
|------|--------|------------|
| Claude Code API changes | High | Comprehensive integration tests, version detection |
| Database performance | Medium | Indexing strategy, connection pooling, caching |
| Async complexity | Medium | Thorough testing, proper error handling |
| Memory leaks | Low | Regular profiling, resource limits |

### Operational Risks
| Risk | Impact | Mitigation |
|------|--------|------------|
| Data loss | High | Regular backups, transaction safety |
| Security breach | High | Input validation, secure connections |
| Scalability issues | Medium | Performance testing, optimization |
| Dependency conflicts | Low | Minimal dependencies, version pinning |

---

## Appendix A: Quick Reference

### Installation
```bash
pip install claude-hooks
# or
uv pip install claude-hooks
```

### Setup
```bash
claude-hooks setup init
```

### Basic Usage
```bash
# View recent events
claude-hooks query list

# Monitor live
claude-hooks monitor live

# Export data
claude-hooks query export events.json

# View statistics
claude-hooks query stats
```

### Database URLs
```bash
# SQLite (default)
sqlite+aiosqlite:///claude_events.db

# PostgreSQL
postgresql+asyncpg://user:pass@localhost:5432/claude_events
```

---

## Appendix B: Development Commands

### Setup
```bash
# Clone repository
git clone https://github.com/yourusername/claude-hooks.git
cd claude-hooks

# Install dependencies
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# Setup pre-commit
pre-commit install
```

### Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov

# Run specific test file
pytest tests/unit/test_storage.py

# Run only fast tests
pytest -m "not slow"
```

### Code Quality
```bash
# Format code
black src/ tests/
ruff --fix src/ tests/

# Type checking
mypy src/

# All checks
pre-commit run --all-files
```

### Documentation
```bash
# Serve documentation locally
mkdocs serve

# Build documentation
mkdocs build

# Deploy to GitHub Pages
mkdocs gh-deploy
```

---

*This implementation plan provides a complete roadmap for developing the Claude Hooks Framework. Each phase builds upon the previous one, ensuring a stable and feature-rich product that meets all requirements specified in the PRD.*