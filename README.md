# AI Agent Learning Platform

A platform for learning and practicing large language model (LLM) application development. This project implements advanced AI Agent capabilities including multi-turn conversations, tool calling, multi-agent collaboration, memory systems, autonomous planning, reflection optimization, code execution, and plugin extensions.

**[📚 Quick Start Guide](QUICKSTART.md)** | **[🚀 Deployment Guide](DEPLOYMENT.md)** | **[👨‍💻 Developer Guide](DEVELOPER.md)** | **[📖 API Documentation](API.md)**

## Features

### Core Capabilities

- **Multi-turn Conversations**: Maintain context across conversation sessions with automatic history management
- **Tool Calling**: Extend agent capabilities with external tools and APIs
- **Multi-Agent Collaboration**: Coordinate multiple agents using LangGraph to solve complex tasks
- **Memory System**: 
  - Short-term memory (recent 10 conversations)
  - Long-term memory (persistent important information)
  - Episodic memory (user preferences and habits)
- **Autonomous Planning**: Break down complex tasks into executable sub-tasks with dependency management
- **Reflection & Self-Improvement**: Analyze execution results and optimize performance over time
- **Code Interpreter**: Execute Python code in a sandboxed Docker environment with resource limits
- **Plugin System**: Dynamically extend functionality through hot-reloadable plugins
- **Workflow Orchestration**: Design and execute complex workflows with visual editor
- **Prompt Template Management**: Create and reuse prompt templates with variable substitution

### Web Interface

- Real-time chat with streaming responses
- Agent configuration management
- Memory system visualization
- Workflow visual editor
- Plugin management dashboard
- Planning and reflection insights

## Technology Stack

- **Core Framework**: LangChain + LangGraph
- **Backend**: Python 3.10+, FastAPI
- **LLM**: OpenAI API compatible interfaces
- **Database**: SQLite (development) / MySQL / PostgreSQL (production)
- **Vector Store**: Chroma
- **Code Execution**: Docker sandbox environment

## Project Structure

```
ai-agent-learning-platform/
├── config/                 # Configuration files
│   └── config.yaml        # Main configuration
├── src/                   # Source code
│   ├── config/           # Configuration management
│   ├── database/         # Database models and connections
│   ├── utils/            # Utility modules (logging, etc.)
│   └── __init__.py
├── data/                  # Data directory (created at runtime)
│   └── chroma/           # Vector store data
├── logs/                  # Log files (created at runtime)
├── plugins/              # Plugin directory
├── tests/                # Test files
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variables example
└── README.md             # This file
```

## Installation

### Prerequisites

- Python 3.10 or higher
- Docker and Docker Compose (for containerized deployment)
- MySQL or PostgreSQL (optional, for production)

### Quick Start with Docker (Recommended)

The fastest way to get started is using Docker Compose:

```bash
# 1. Clone the repository
git clone <repository-url>
cd ai-agent-learning-platform

# 2. Configure environment
cp .env.example .env
# Edit .env and add your OpenAI API key

# 3. Start all services
docker-compose -f docker-compose.dev.yml up

# Access the application:
# - Backend API: http://localhost:8000
# - Frontend: http://localhost:3000
# - API Docs: http://localhost:8000/docs
```

For production deployment, see [DEPLOYMENT.md](DEPLOYMENT.md).

### Local Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key and other settings
```

5. Create necessary directories:
```bash
mkdir -p data/chroma logs plugins
```

## Configuration

The platform uses YAML configuration files with environment variable support.

### Main Configuration

Edit `config/config.yaml` to customize:

- Database connection (SQLite/MySQL/PostgreSQL)
- LLM settings (API endpoint, model, parameters)
- Logging configuration
- Session and memory settings
- Plugin configuration

### Environment Variables

Set the following in your `.env` file:

- `OPENAI_API_KEY`: Your OpenAI API key
- `OPENAI_API_BASE`: API endpoint (default: https://api.openai.com/v1)
- `OPENAI_MODEL`: Model name (default: gpt-3.5-turbo)
- `DATABASE_URL`: Database connection URL
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Running the Application

### Development Mode

#### Local Development

```bash
python main.py
```

The API will be available at `http://localhost:8000`

#### Docker Development

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up

# Start in detached mode
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop services
docker-compose -f docker-compose.dev.yml down
```

### Production Mode

#### Local Production

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Docker Production

```bash
# Copy and configure production environment
cp .env.production .env
# Edit .env with your production settings

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md)

## Documentation

### API Documentation

Once the application is running, visit:

- **Swagger UI**: `http://localhost:8000/docs` - Interactive API documentation
- **ReDoc**: `http://localhost:8000/redoc` - Alternative API documentation
- **API Guide**: [API.md](API.md) - Detailed API reference with examples

### Additional Documentation

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Complete deployment guide for development and production
- **[DEVELOPER.md](DEVELOPER.md)** - Developer guide with architecture, extension guides, and best practices
- **[SETUP.md](SETUP.md)** - Quick setup guide
- **[Design Document](.kiro/specs/ai-agent-learning-platform/design.md)** - Technical design and architecture
- **[Requirements](.kiro/specs/ai-agent-learning-platform/requirements.md)** - Functional requirements

## Testing

Run tests with pytest:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_config.py
```

## Development

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
pylint src/

# Type checking
mypy src/
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## Architecture

The platform follows a modular architecture:

1. **Configuration Layer**: Manages application settings from YAML and environment variables
2. **Database Layer**: SQLAlchemy models and connection management
3. **Core Layer**: Business logic and agent capabilities
4. **API Layer**: FastAPI endpoints and WebSocket interfaces
5. **Tool Layer**: Extensible tools and plugins

## Logging

The platform uses structured logging with:

- Timestamp for each log entry
- Component name identification
- Log level categorization (DEBUG, INFO, WARNING, ERROR)
- Output to both file and console
- Configurable log levels
- Automatic log rotation

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch
3. Write tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

For detailed contribution guidelines, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for a list of changes and version history.

## License

[Add your license here]

## Acknowledgments

This project is inspired by advanced AI Agent architectures including:

- AutoGPT
- BabyAGI
- MemGPT
- LangChain
- LangGraph

## Support

For issues and questions:

- 📖 Check the [documentation](README.md)
- 🐛 Report bugs via [GitHub Issues](https://github.com/your-repo/issues)
- 💬 Ask questions in [GitHub Discussions](https://github.com/your-repo/discussions)
- 📧 Contact maintainers: [your-email@example.com]

---

**Built with ❤️ using LangChain, LangGraph, and FastAPI**
