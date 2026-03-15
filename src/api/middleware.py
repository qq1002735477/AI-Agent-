"""API middleware for error handling and logging."""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from typing import Union
import traceback
from datetime import datetime

from src.utils import StructuredLogger

logger = StructuredLogger("API")


class ErrorResponse:
    """Standard error response format."""
    
    def __init__(
        self,
        code: str,
        message: str,
        details: dict = None,
        status_code: int = 500
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = status_code
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
                "timestamp": datetime.now().isoformat()
            }
        }


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    Handle HTTP exceptions.
    
    Requirements: 15.3
    """
    logger.error(
        f"HTTP error: {exc.status_code} - {exc.detail}",
        path=str(request.url),
        method=request.method,
        status_code=exc.status_code
    )
    
    error = ErrorResponse(
        code="HTTP_ERROR",
        message=exc.detail,
        status_code=exc.status_code
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error.to_dict()
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle request validation errors.
    
    Requirements: 15.3
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.error(
        "Validation error",
        path=str(request.url),
        method=request.method,
        errors=errors
    )
    
    error = ErrorResponse(
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details={"errors": errors},
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error.to_dict()
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle all other exceptions.
    
    Requirements: 15.3
    """
    # Log full traceback
    logger.error(
        f"Unhandled exception: {str(exc)}",
        error=exc,
        path=str(request.url),
        method=request.method,
        traceback=traceback.format_exc()
    )
    
    # Return friendly error message
    error = ErrorResponse(
        code="INTERNAL_ERROR",
        message="An internal error occurred. Please try again later.",
        details={"error_type": type(exc).__name__},
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error.to_dict()
    )


def setup_exception_handlers(app):
    """
    Setup exception handlers for the FastAPI app.
    
    Requirements: 15.3
    """
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
