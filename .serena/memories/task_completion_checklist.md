# Claude Hooks Framework - Task Completion Checklist

## Before Marking Tasks Complete

### Code Quality
- [ ] Run `ruff --fix src/ tests/` and ensure no errors
- [ ] Run `black src/ tests/` and ensure formatting is applied
- [ ] Run `mypy src/` and ensure no type errors
- [ ] Run `pre-commit run --all-files` and ensure all checks pass

### Testing
- [ ] Write/update unit tests for new functionality
- [ ] Ensure test coverage ≥85% with `pytest --cov=claude_hooks`
- [ ] Run async tests with `pytest --asyncio-mode=auto`
- [ ] Test both SQLite and PostgreSQL if database changes made

### Database Changes
- [ ] Create Alembic migration if schema changes: `alembic revision --autogenerate -m "Description"`
- [ ] Test migration upgrade: `alembic upgrade head`
- [ ] Test migration downgrade: `alembic downgrade -1`
- [ ] Update models and ensure async compatibility

### CLI Changes
- [ ] Update help text and examples for modified commands
- [ ] Test CLI commands manually with sample data
- [ ] Ensure Rich formatting displays correctly
- [ ] Validate error handling and user feedback

### Documentation
- [ ] Update docstrings for modified functions/classes
- [ ] Update CLI help text and examples
- [ ] Add/update memory files if architectural changes
- [ ] Update type hints and ensure mypy passes

### Performance & Security
- [ ] Validate async operations don't block the event loop
- [ ] Check for proper resource cleanup (database connections, files)
- [ ] Ensure proper error handling and graceful degradation
- [ ] Validate input sanitization and security practices

## Final Validation
- [ ] Run full test suite: `pytest`
- [ ] Test core workflows end-to-end
- [ ] Check for memory leaks in async operations
- [ ] Validate configuration loading works correctly
