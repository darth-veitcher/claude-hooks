# Claude Hooks Framework - Code Style & Conventions

## Code Style Tools
- **Black** - Code formatter (line length: 120)
- **Ruff** - Fast Python linter (replaces flake8, isort, etc.)
- **MyPy** - Static type checker (strict mode enabled)
- **Pre-commit hooks** - Automated quality checks

## Python Conventions
- **Python 3.11+** - Modern Python features and type hints
- **Async/await** - All I/O operations use async patterns
- **Type hints** - Comprehensive type annotations required
- **Pydantic models** - Data validation with Pydantic v2
- **Structured logging** - Use structlog for consistent logging

## Naming Conventions
- **Files/modules** - snake_case (e.g., `async_storage.py`)
- **Classes** - PascalCase (e.g., `ClaudeEvent`, `AsyncStorageManager`)
- **Functions/variables** - snake_case (e.g., `store_event`, `database_url`)
- **Constants** - UPPER_SNAKE_CASE (e.g., `MAX_PAYLOAD_SIZE`)
- **Private members** - Leading underscore (e.g., `_init_async`)

## Project Structure Patterns
- **Domain separation** - core/ (business logic), cli/ (interface), utils/ (shared)
- **Async everywhere** - Use async/await for all I/O operations
- **Error handling** - Custom exceptions with proper inheritance
- **Configuration** - Pydantic Settings for environment-based config
- **Testing** - Pytest with async support and comprehensive fixtures

## Documentation Standards
- **Docstrings** - Google style docstrings for all public functions/classes
- **Type hints** - All function signatures must have type annotations
- **Comments** - Explain why, not what (code should be self-documenting)
- **Examples** - Include usage examples in CLI help text

## Database Conventions
- **SQLAlchemy v2** - Modern declarative syntax with Mapped types
- **Async sessions** - All database operations use async session managers
- **Migrations** - Alembic for all schema changes
- **Indexing** - Proper indexing for query performance
