"""Prompt template management API routes."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime

from src.prompt_template import PromptTemplateManager, PromptTemplateDefinition
from src.database import get_db_manager

router = APIRouter(prefix="/api/templates", tags=["templates"])


class CreateTemplateRequest(BaseModel):
    """Create template request model."""
    name: str = Field(..., min_length=1, max_length=100, description="Template name")
    description: str = Field(default="", max_length=500, description="Template description")
    template: str = Field(..., min_length=1, description="Template content with {{variable}} placeholders")
    variables: List[str] = Field(..., description="List of variable names used in template")


class TemplateResponse(BaseModel):
    """Template response model."""
    id: str
    name: str
    description: str
    template: str
    variables: List[str]
    created_at: float


class RenderTemplateRequest(BaseModel):
    """Render template request model."""
    variables: Dict[str, Any] = Field(..., description="Variable values for template rendering")


class RenderTemplateResponse(BaseModel):
    """Render template response model."""
    template_name: str
    rendered: str


def get_template_manager() -> PromptTemplateManager:
    """Get template manager dependency."""
    db_manager = get_db_manager()
    return PromptTemplateManager(db_manager.get_session())


@router.post("", response_model=TemplateResponse, status_code=201)
async def create_template(
    request: CreateTemplateRequest,
    manager: PromptTemplateManager = Depends(get_template_manager)
) -> TemplateResponse:
    """
    Create a new prompt template.
    
    Requirements: 10.1, 10.3, 10.4
    """
    try:
        # Create template definition
        import uuid
        template_id = str(uuid.uuid4())
        now = datetime.now().timestamp()
        
        template_def = PromptTemplateDefinition(
            id=template_id,
            name=request.name,
            description=request.description,
            template=request.template,
            variables=request.variables,
            created_at=now
        )
        
        # Save template
        created_template = await manager.create_template(template_def)
        
        return TemplateResponse(
            id=created_template.id,
            name=created_template.name,
            description=created_template.description,
            template=created_template.template,
            variables=created_template.variables,
            created_at=created_template.created_at
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


@router.get("", response_model=List[TemplateResponse])
async def list_templates(
    manager: PromptTemplateManager = Depends(get_template_manager)
) -> List[TemplateResponse]:
    """
    List all prompt templates.
    
    Requirements: 10.1, 10.3, 10.4
    """
    try:
        templates = await manager.list_templates()
        
        return [
            TemplateResponse(
                id=template.id,
                name=template.name,
                description=template.description,
                template=template.template,
                variables=template.variables,
                created_at=template.created_at
            )
            for template in templates
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list templates: {str(e)}")


@router.post("/{template_name}/render", response_model=RenderTemplateResponse)
async def render_template(
    template_name: str,
    request: RenderTemplateRequest,
    manager: PromptTemplateManager = Depends(get_template_manager)
) -> RenderTemplateResponse:
    """
    Render a prompt template with provided variables.
    
    Requirements: 10.1, 10.3, 10.4
    """
    try:
        # Render template
        rendered = await manager.render_template(template_name, request.variables)
        
        return RenderTemplateResponse(
            template_name=template_name,
            rendered=rendered
        )
    
    except ValueError as e:
        # Template not found or missing variables
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to render template: {str(e)}")
