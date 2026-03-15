# AI Agent Learning Platform - Setup Guide

This guide will help you set up the AI Agent Learning Platform development environment.

## Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Git
- Docker (optional, for code interpreter functionality)

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your configuration
# At minimum, set your OpenAI API key:
# OPENAI_API_KEY=your_api_key_here
```

### 5. Verify Setup

```bash
python verify_setup.py
```

You should see all verification tests pass.

### 6. Run the Application

```bash
python main.py
```

The API will be available at `http://localhost:8000`

## Project Structure

```
ai-agent-learning-platform/
├── config/                 # Configuration files
│   └── config.yaml        # Main YAML configuration
├── src/                   # Source code
│   ├── config/           # Configuration management
│   │   ├── __init__.py
│   │   └── config_manager.py
│   ├── database/         # Database models and connections
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   └── models.py
│   ├── utils/            # Utility modules
│   │   ├── __init__.py
│   │   └── logger.py
│   └── __init__.py
├── tests/                 # Test files
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── __init__.py
├── data/                  # Data directory (created at runtime)
├── logs/                  # Log files (created at runtime)
├── plugins/              # Plugin directory
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variables example
├── .gitignore           # Git ignore rules
├── pytest.ini           # Pytest configuration
├── verify_setup.py      # Setup verification script
└── README.md            # Project documentation
```

## Configuration

### Environment Variables

The following environment variables can be set in your `.env` file:

#### LLM Configuration
- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_API_BASE`: API endpoint (default: https://api.openai.com/v1)
- `OPENAI_MODEL`: Model name (default: gpt-3.5-turbo)

#### Database Configuration
- `DATABASE_URL`: Database connection URL
  - SQLite (default): `sqlite:///./data/ai_agent_platform.db`
  - MySQL: `mysql+pymysql://user:password@localhost:3306/ai_agent_platform`
  - PostgreSQL: `postgresql://user:password@localhost:5432/ai_agent_platform`

#### Logging Configuration
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `LOG_FILE`: Log file path (default: ./logs/app.log)

#### Application Configuration
- `APP_ENV`: Environment (development, production)
- `APP_HOST`: Server host (default: 0.0.0.0)
- `APP_PORT`: Server port (default: 8000)

### YAML Configuration

The main configuration file is `config/config.yaml`. It supports:

- Database settings (connection pooling, timeouts)
- LLM settings (model, temperature, max tokens)
- Vector store configuration
- Logging configuration
- Session and memory settings
- Tool and plugin configuration

Environment variables in YAML are resolved using the syntax:
```yaml
key: ${ENV_VAR:default_value}
```

## Database Setup

### SQLite (Default)

SQLite is used by default for development. No additional setup required.

### MySQL

1. Install MySQL server
2. Create database:
```sql
CREATE DATABASE ai_agent_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
3. Update `DATABASE_URL` in `.env`:
```
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/ai_agent_platform
```

### PostgreSQL

1. Install PostgreSQL server
2. Create database:
```sql
CREATE DATABASE ai_agent_platform;
```
3. Update `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql://user:password@localhost:5432/ai_agent_platform
```

## Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_config.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run only unit tests
pytest tests/unit/

# Run with verbose output
pytest -v
```

## Development Workflow

### 1. Code Formatting

```bash
# Format code with black
black src/ tests/

# Check formatting
black --check src/ tests/
```

### 2. Linting

```bash
# Run pylint
pylint src/

# Run mypy for type checking
mypy src/
```

### 3. Running the Development Server

```bash
# Run with auto-reload
python main.py

# Or use uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. API Documentation

Once the server is running, access:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Logging

The platform uses structured logging with the following features:

- **Timestamp**: ISO format timestamp for each log entry
- **Component Name**: Identifies which component generated the log
- **Log Levels**: DEBUG, INFO, WARNING, ERROR
- **Multiple Outputs**: Console and file output
- **Log Rotation**: Automatic rotation when file size exceeds 10MB
- **Configurable**: Log level and output can be configured

Logs are stored in the `logs/` directory by default.

## Troubleshooting

### Import Errors

If you encounter import errors, ensure:
1. Virtual environment is activated
2. All dependencies are installed: `pip install -r requirements.txt`
3. You're running from the project root directory

### Database Connection Errors

If database connection fails:
1. Check `DATABASE_URL` in `.env` is correct
2. For MySQL/PostgreSQL, ensure the database server is running
3. Verify database credentials and permissions
4. Check if the database exists

### Port Already in Use

If port 8000 is already in use:
1. Change `APP_PORT` in `.env`
2. Or specify port when running: `python main.py` (edit main.py to use different port)

### Permission Errors

If you encounter permission errors:
1. Ensure you have write permissions for `data/` and `logs/` directories
2. On Linux/macOS, you may need to adjust file permissions

## Next Steps

After completing the setup:

1. Review the [README.md](README.md) for project overview
2. Check the [requirements documentation](.kiro/specs/ai-agent-learning-platform/requirements.md)
3. Review the [design documentation](.kiro/specs/ai-agent-learning-platform/design.md)
4. Start implementing features according to the [task list](.kiro/specs/ai-agent-learning-platform/tasks.md)

## Getting Help

If you encounter issues:

1. Check this setup guide
2. Review error messages in logs
3. Run `python verify_setup.py` to diagnose issues
4. Check the project documentation
5. Open an issue on GitHub

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Pytest Documentation](https://docs.pytest.org/)
