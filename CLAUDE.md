# Project Standards and Guidelines

## Environment Setup
- Python 3.9+
- Aiogram 3.x
- SQLite for database
- APScheduler for background tasks

## Linting Commands
```bash
# Run these commands before submitting code
pip install flake8 mypy black isort
flake8 admin_bot/
mypy admin_bot/
black admin_bot/
isort admin_bot/
```

## Testing Commands
```bash
# Run tests with pytest
pip install pytest pytest-asyncio
pytest tests/
```

## Error Handling Patterns
1. Use exception hierarchies with a base custom exception
2. Always include context in exceptions
3. Handle Telegram API errors gracefully
4. Log all errors with appropriate levels
5. Never suppress exceptions silently

## Coding Standards
1. Follow PEP 8 guidelines
2. Use type hints throughout
3. Document all public functions and classes
4. Keep functions small and focused
5. Prefer dependency injection
6. Use async/await consistently

## Resource Management
1. Close database connections properly
2. Implement proper cleanup for background tasks
3. Handle Telegram API rate limits
4. Use connection pooling for database

## Unsafe Patterns to Avoid
1. Global mutable state
2. Blocking operations in async code
3. Raw SQL queries without parameters
4. Hard-coded credentials
5. Unhandled exceptions