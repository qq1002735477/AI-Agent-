# Contributing to AI Agent Learning Platform

Thank you for your interest in contributing to the AI Agent Learning Platform! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Documentation](#documentation)
- [Pull Request Process](#pull-request-process)
- [Community](#community)

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors, regardless of background or identity.

### Our Standards

**Positive behaviors include:**
- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behaviors include:**
- Harassment, trolling, or discriminatory comments
- Publishing others' private information
- Other conduct which could reasonably be considered inappropriate

### Enforcement

Instances of unacceptable behavior may be reported to the project maintainers. All complaints will be reviewed and investigated promptly and fairly.

## Getting Started

### Prerequisites

- Python 3.10+
- Docker and Docker Compose
- Git
- A GitHub account

### Setting Up Development Environment

1. **Fork the repository** on GitHub

2. **Clone your fork**:
```bash
git clone https://github.com/your-username/ai-agent-learning-platform.git
cd ai-agent-learning-platform
```

3. **Add upstream remote**:
```bash
git remote add upstream https://github.com/original-repo/ai-agent-learning-platform.git
```

4. **Create virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

5. **Install dependencies**:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies
```

6. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your settings
```

7. **Run tests**:
```bash
pytest
```

## How to Contribute

### Types of Contributions

We welcome various types of contributions:

#### 🐛 Bug Reports

Found a bug? Please create an issue with:
- Clear, descriptive title
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Error messages and logs
- Screenshots if applicable

#### ✨ Feature Requests

Have an idea? Create an issue describing:
- The problem you're trying to solve
- Your proposed solution
- Alternative solutions considered
- Additional context

#### 📝 Documentation

Help improve our docs:
- Fix typos or clarify existing documentation
- Add examples and tutorials
- Translate documentation
- Improve API documentation

#### 💻 Code Contributions

- Fix bugs
- Implement new features
- Improve performance
- Refactor code
- Add tests

#### 🧪 Testing

- Write unit tests
- Write integration tests
- Write property-based tests
- Improve test coverage

## Development Workflow

### 1. Create a Branch

```bash
# Update your fork
git checkout main
git pull upstream main

# Create feature branch
git checkout -b feature/my-feature
# or
git checkout -b fix/bug-description
```

Branch naming conventions:
- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation changes
- `test/` - Test additions/changes
- `refactor/` - Code refactoring
- `chore/` - Maintenance tasks

### 2. Make Changes

- Write clean, readable code
- Follow coding standards (see below)
- Add tests for new functionality
- Update documentation as needed
- Keep commits focused and atomic

### 3. Commit Changes

Use clear, descriptive commit messages:

```bash
git add .
git commit -m "feat: add new feature"
```

Commit message format:
```
<type>: <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Test additions/changes
- `chore`: Maintenance tasks

Example:
```
feat: add code execution timeout configuration

- Add timeout parameter to CodeInterpreter
- Update configuration schema
- Add tests for timeout behavior

Closes #123
```

### 4. Push Changes

```bash
git push origin feature/my-feature
```

### 5. Create Pull Request

- Go to GitHub and create a pull request
- Fill out the PR template
- Link related issues
- Request review from maintainers

## Coding Standards

### Python Style Guide

We follow [PEP 8](https://pep8.org/) with some modifications:

- **Line length**: 100 characters (not 79)
- **Indentation**: 4 spaces
- **Quotes**: Double quotes for strings
- **Imports**: Organized and sorted

### Code Formatting

Use **Black** for automatic formatting:

```bash
black src/ tests/
```

### Linting

Use **flake8** and **pylint**:

```bash
flake8 src/ tests/
pylint src/
```

### Type Hints

All public functions must have type hints:

```python
def process_message(
    session_id: str,
    message: str,
    config: AgentConfig
) -> str:
    """Process user message and return response."""
    pass
```

### Docstrings

Use Google-style docstrings:

```python
def my_function(param1: str, param2: int) -> bool:
    """Brief description of function.
    
    Longer description if needed.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When param2 is negative
    """
    pass
```

### Naming Conventions

- **Classes**: `PascalCase`
- **Functions/Methods**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: `_leading_underscore`
- **Module names**: `lowercase_with_underscores`

### Code Organization

```python
# Standard library imports
import os
import sys

# Third-party imports
import requests
from fastapi import FastAPI

# Local imports
from src.config import get_config
from src.utils import logger
```

## Testing Guidelines

### Test Structure

```
tests/
├── unit/           # Unit tests
├── property/       # Property-based tests
├── integration/    # Integration tests
└── conftest.py     # Shared fixtures
```

### Writing Tests

#### Unit Tests

```python
import pytest

class TestMyFeature:
    @pytest.fixture
    def setup(self):
        """Setup test fixtures"""
        return MyClass()
    
    def test_basic_functionality(self, setup):
        """Test basic functionality"""
        result = setup.my_method()
        assert result == expected_value
    
    @pytest.mark.asyncio
    async def test_async_method(self, setup):
        """Test async method"""
        result = await setup.async_method()
        assert result is not None
```

#### Property-Based Tests

```python
from hypothesis import given, strategies as st

class TestProperties:
    @given(st.text(min_size=1))
    def test_property(self, input_text):
        """
        Feature: ai-agent-learning-platform, Property X: Description
        """
        result = process(input_text)
        assert len(result) > 0
```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_feature.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run property tests with more examples
pytest tests/property/ --hypothesis-profile=ci
```

### Test Coverage

- Aim for >80% code coverage
- All new features must include tests
- Bug fixes should include regression tests

## Documentation

### Code Documentation

- Add docstrings to all public functions and classes
- Include type hints
- Provide usage examples in docstrings

### User Documentation

When adding features, update:
- README.md (if applicable)
- API.md (for API changes)
- DEVELOPER.md (for developer-facing changes)
- DEPLOYMENT.md (for deployment changes)

### Examples

Add examples to the `examples/` directory:

```python
# examples/my_feature_example.py
"""
Example demonstrating how to use the new feature.
"""

from src.my_module import MyFeature

# Create instance
feature = MyFeature()

# Use the feature
result = feature.do_something()
print(result)
```

## Pull Request Process

### Before Submitting

- [ ] Code follows style guidelines
- [ ] All tests pass
- [ ] New tests added for new functionality
- [ ] Documentation updated
- [ ] Commit messages are clear
- [ ] Branch is up to date with main

### PR Checklist

When creating a PR, ensure:

- [ ] Title clearly describes the change
- [ ] Description explains what and why
- [ ] Related issues are linked
- [ ] Screenshots included (if UI changes)
- [ ] Breaking changes are documented
- [ ] Changelog updated (if applicable)

### Review Process

1. **Automated Checks**: CI/CD runs tests and linting
2. **Code Review**: Maintainers review your code
3. **Feedback**: Address review comments
4. **Approval**: At least one maintainer approval required
5. **Merge**: Maintainer merges your PR

### After Merge

- Delete your feature branch
- Update your fork:
```bash
git checkout main
git pull upstream main
git push origin main
```

## Community

### Communication Channels

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: General questions and discussions
- **Pull Requests**: Code contributions

### Getting Help

- Check existing documentation
- Search existing issues
- Ask in GitHub Discussions
- Create a new issue if needed

### Recognition

Contributors will be:
- Listed in CHANGELOG.md
- Mentioned in release notes
- Added to contributors list

## Development Tips

### Debugging

```python
# Use ipdb for debugging
import ipdb; ipdb.set_trace()

# Or use breakpoint()
breakpoint()
```

### Performance Profiling

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(10)
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

## Questions?

Don't hesitate to ask! Create an issue or start a discussion if you have questions.

---

Thank you for contributing to AI Agent Learning Platform! 🎉
