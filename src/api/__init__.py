"""API routes package."""

from .agents import router as agents_router
from .sessions import router as sessions_router
from .memories import router as memories_router
from .workflows import router as workflows_router
from .plugins import router as plugins_router
from .templates import router as templates_router
from .planning import router as planning_router
from .code import router as code_router
from .websocket import router as websocket_router

__all__ = [
    "agents_router",
    "sessions_router",
    "memories_router",
    "workflows_router",
    "plugins_router",
    "templates_router",
    "planning_router",
    "code_router",
    "websocket_router",
]
