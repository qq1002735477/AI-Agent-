"""Prompt template manager implementation."""

import re
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional

from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from src.database.models import PromptTemplateModel
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PromptTemplateDefinition(BaseModel):
    """Prompt template definition data class.
    
    Validates: Requirements 10.2
    """
    
    name: str = Field(..., min_length=1, max_length=255, description="Template name")
    description: Optional[str] = Field(None, description="Template description")
    template: str = Field(..., min_length=1, description="Template content with {{variable}} placeholders")
    variables: List[str] = Field(default_factory=list, description="List of variable names in template")
    created_at: Optional[float] = Field(default=None, description="Creation timestamp")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate template name."""
        if not v or not v.strip():
            raise ValueError("Template name cannot be empty")
        return v.strip()
    
    @field_validator('template')
    @classmethod
    def validate_template(cls, v: str) -> str:
        """Validate template content."""
        if not v or not v.strip():
            raise ValueError("Template content cannot be empty")
        return v
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "greeting_template",
                "description": "A simple greeting template",
                "template": "Hello {{name}}, welcome to {{platform}}!",
                "variables": ["name", "platform"]
            }
        }
    }


class PromptTemplateManager:
    """Prompt template manager for creating, storing, and rendering templates.
    
    Validates: Requirements 10.1, 10.2, 10.3, 10.4, 10.5, 10.6
    """
    
    def __init__(self, db_session: Session):
        """Initialize the prompt template manager.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session
        self.templates: Dict[str, PromptTemplateDefinition] = {}
        logger.info("PromptTemplateManager initialized")
    
    async def create_template(self, template_def: PromptTemplateDefinition) -> PromptTemplateDefinition:
        """Create and validate a new prompt template.
        
        Validates: Requirements 10.1, 10.2, 10.6
        
        Args:
            template_def: Template definition to create
            
        Returns:
            Created template definition
            
        Raises:
            ValueError: If template validation fails or template name already exists
        """
        logger.info(f"Creating template: {template_def.name}")
        
        # Validate template syntax and extract variables
        self._validate_template(template_def)
        
        # Check if template name already exists
        existing = self.db.query(PromptTemplateModel).filter(
            PromptTemplateModel.name == template_def.name
        ).first()
        
        if existing:
            raise ValueError(f"Template with name '{template_def.name}' already exists")
        
        # Set creation timestamp if not provided
        if template_def.created_at is None:
            template_def.created_at = datetime.utcnow().timestamp()
        
        # Persist to database
        db_template = PromptTemplateModel(
            id=str(uuid.uuid4()),
            name=template_def.name,
            description=template_def.description,
            template=template_def.template,
            variables=template_def.variables,
            created_at=datetime.fromtimestamp(template_def.created_at)
        )
        
        self.db.add(db_template)
        self.db.commit()
        self.db.refresh(db_template)
        
        # Cache in memory
        self.templates[template_def.name] = template_def
        
        logger.info(f"Template '{template_def.name}' created successfully")
        return template_def
    
    async def get_template(self, template_name: str) -> Optional[PromptTemplateDefinition]:
        """Retrieve a template by name.
        
        Args:
            template_name: Name of the template to retrieve
            
        Returns:
            Template definition if found, None otherwise
        """
        # Check memory cache first
        if template_name in self.templates:
            return self.templates[template_name]
        
        # Query database
        db_template = self.db.query(PromptTemplateModel).filter(
            PromptTemplateModel.name == template_name
        ).first()
        
        if not db_template:
            return None
        
        # Convert to definition and cache
        template_def = PromptTemplateDefinition(
            name=db_template.name,
            description=db_template.description,
            template=db_template.template,
            variables=db_template.variables,
            created_at=db_template.created_at.timestamp()
        )
        
        self.templates[template_name] = template_def
        return template_def
    
    async def list_templates(self) -> List[PromptTemplateDefinition]:
        """List all available templates.
        
        Returns:
            List of all template definitions
        """
        db_templates = self.db.query(PromptTemplateModel).all()
        
        templates = []
        for db_template in db_templates:
            template_def = PromptTemplateDefinition(
                name=db_template.name,
                description=db_template.description,
                template=db_template.template,
                variables=db_template.variables,
                created_at=db_template.created_at.timestamp()
            )
            templates.append(template_def)
            # Update cache
            self.templates[db_template.name] = template_def
        
        return templates
    
    async def delete_template(self, template_name: str) -> bool:
        """Delete a template by name.
        
        Args:
            template_name: Name of the template to delete
            
        Returns:
            True if template was deleted, False if not found
        """
        db_template = self.db.query(PromptTemplateModel).filter(
            PromptTemplateModel.name == template_name
        ).first()
        
        if not db_template:
            logger.warning(f"Template '{template_name}' not found for deletion")
            return False
        
        self.db.delete(db_template)
        self.db.commit()
        
        # Remove from cache
        if template_name in self.templates:
            del self.templates[template_name]
        
        logger.info(f"Template '{template_name}' deleted successfully")
        return True
    
    async def render_template(
        self,
        template_name: str,
        variables: Dict[str, Any]
    ) -> str:
        """Render a template with variable substitution using LangChain.
        
        Validates: Requirements 10.3, 10.4, 10.5
        
        Args:
            template_name: Name of the template to render
            variables: Dictionary mapping variable names to values
            
        Returns:
            Rendered template string with variables replaced
            
        Raises:
            ValueError: If template not found or required variables are missing
        """
        logger.info(f"Rendering template: {template_name}")
        
        # Get template
        template_def = await self.get_template(template_name)
        if not template_def:
            raise ValueError(f"Template '{template_name}' not found")
        
        # Check for missing required variables
        missing_vars = set(template_def.variables) - set(variables.keys())
        if missing_vars:
            error_msg = f"Missing required variables: {', '.join(sorted(missing_vars))}"
            logger.error(f"Template rendering failed: {error_msg}")
            raise ValueError(error_msg)
        
        # Use LangChain PromptTemplate for rendering
        # Convert {{variable}} syntax to {variable} for LangChain
        langchain_template = template_def.template.replace('{{', '{').replace('}}', '}')
        
        prompt = PromptTemplate(
            template=langchain_template,
            input_variables=template_def.variables
        )
        
        # Render with provided variables
        rendered = prompt.format(**variables)
        
        logger.info(f"Template '{template_name}' rendered successfully")
        return rendered
    
    def _validate_template(self, template_def: PromptTemplateDefinition) -> None:
        """Validate template syntax and variable consistency.
        
        Validates: Requirements 10.1
        
        Args:
            template_def: Template definition to validate
            
        Raises:
            ValueError: If template syntax is invalid or variables don't match
        """
        # Extract variables from template using {{variable}} syntax
        found_vars = re.findall(r'\{\{(\w+)\}\}', template_def.template)
        found_vars_set = set(found_vars)
        declared_vars_set = set(template_def.variables)
        
        # Check if declared variables match found variables
        if found_vars_set != declared_vars_set:
            extra_declared = declared_vars_set - found_vars_set
            extra_found = found_vars_set - declared_vars_set
            
            error_parts = []
            if extra_declared:
                error_parts.append(f"declared but not used: {', '.join(sorted(extra_declared))}")
            if extra_found:
                error_parts.append(f"used but not declared: {', '.join(sorted(extra_found))}")
            
            error_msg = f"Template variables mismatch - {'; '.join(error_parts)}"
            logger.error(f"Template validation failed: {error_msg}")
            raise ValueError(error_msg)
        
        # Validate that template can be parsed by LangChain
        try:
            langchain_template = template_def.template.replace('{{', '{').replace('}}', '}')
            PromptTemplate(
                template=langchain_template,
                input_variables=template_def.variables
            )
        except Exception as e:
            error_msg = f"Invalid template syntax: {str(e)}"
            logger.error(f"Template validation failed: {error_msg}")
            raise ValueError(error_msg)
        
        logger.debug(f"Template '{template_def.name}' validated successfully")
