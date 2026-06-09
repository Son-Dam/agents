---
name: run-tests
description: Run test suite with coverage reporting
triggers: [test, pytest, coverage]
---

# Run Tests

Runs the full test suite with coverage reporting.

## Run All Tests
```bash
pytest tests/ --cov=src --cov-report=term-missing
```

## Run Specific Test
```bash
pytest tests/unit/ -v -k "test_name"
```
