# Claude Hooks Framework - Project Overview

## Purpose
The Claude Hooks Framework is a lightweight Python framework for capturing and analyzing Claude Code lifecycle events. It provides comprehensive observability into AI-assisted development workflows by leveraging Claude Code's built-in hooks system.

## Tech Stack
- **Python 3.11+** - Modern Python with async support
- **Pydantic v2** - Data validation and serialization
- **SQLAlchemy v2 (async)** - Database ORM with async support
- **Typer** - Modern CLI framework
- **Rich** - Beautiful CLI interfaces
- **AsyncIO** - Async programming support
- **Alembic** - Database migrations
- **Pytest + pytest-asyncio** - Testing framework

## Architecture Overview
- **Core Event System** - Capture 9 Claude Code lifecycle events
- **Dual Database Support** - SQLite for development, PostgreSQL for production
- **Rich CLI Interface** - Query, monitoring, and management tools
- **Real-Time Monitoring** - Live dashboards with sub-second updates
- **Storage Layer** - Async storage manager with connection pooling

## Key Components
- `src/claude_hooks/cli/` - CLI commands (capture, query, setup, monitor)
- `src/claude_hooks/core/` - Core models, events, storage, config
- `src/claude_hooks/utils/` - Logging and JSON utilities
- `tests/` - Comprehensive test suite
- `alembic/` - Database migration scripts

## Current Status
- Phase 1: Core Event System - IMPLEMENTED (98% coverage)
- Phase 2: Storage & Query Layer - IMPLEMENTED (84% coverage)
- Missing Component: **Hooks Installation System** - NOT IMPLEMENTED

## Critical Gap Identified
The framework currently assumes Claude Code hooks are already configured in `.claude/settings.json` to call the capture commands, but provides no mechanism to actually install or configure these hooks.
