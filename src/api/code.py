"""Code execution API routes."""

from typing import List, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from src.code_interpreter import CodeInterpreter, CodeExecutionResult

router = APIRouter(prefix="/api/code", tags=["code"])


class ExecuteCodeRequest(BaseModel):
    """Execute code request model."""
    code: str = Field(..., min_length=1, description="Python code to execute")


class ExecuteCodeResponse(BaseModel):
    """Execute code response model."""
    success: bool
    stdout: str
    stderr: str
    return_value: Any = None
    execution_time: float
    images: List[str] = Field(default_factory=list, description="Base64 encoded images")


def get_code_interpreter() -> CodeInterpreter:
    """Get code interpreter dependency."""
    return CodeInterpreter()


@router.post("/execute", response_model=ExecuteCodeResponse)
async def execute_code(
    request: ExecuteCodeRequest,
    interpreter: CodeInterpreter = Depends(get_code_interpreter)
) -> ExecuteCodeResponse:
    """
    Execute Python code in a sandboxed environment.
    
    Requirements: 8.1, 8.2
    
    The code interpreter:
    - Runs code in an isolated environment
    - Has a 30-second timeout
    - Has a 512MB memory limit
    - Supports common data analysis libraries (numpy, pandas, matplotlib)
    - Restricts file system and network access
    """
    try:
        # Validate code safety
        if not interpreter.validate_code(request.code):
            raise HTTPException(
                status_code=400,
                detail="Code contains dangerous operations (file system access, network access, etc.)"
            )
        
        # Execute code
        result = await interpreter.execute_code(request.code)
        
        return ExecuteCodeResponse(
            success=result.success,
            stdout=result.stdout,
            stderr=result.stderr,
            return_value=result.return_value,
            execution_time=result.execution_time,
            images=result.images
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to execute code: {str(e)}")
