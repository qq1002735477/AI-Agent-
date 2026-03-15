"""Unit tests for prompt template manager."""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, PromptTemplateModel
from src.prompt_template.prompt_template_manager import (
    PromptTemplateDefinition,
    PromptTemplateManager,
)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def template_manager(db_session):
    """Create a template manager instance."""
    return PromptTemplateManager(db_session)


@pytest.fixture
def sample_template():
    """Create a sample template definition."""
    return PromptTemplateDefinition(
        name="greeting",
        description="A greeting template",
        template="Hello {{name}}, welcome to {{platform}}!",
        variables=["name", "platform"]
    )


class TestPromptTemplateDefinition:
    """Test PromptTemplateDefinition data class."""
    
    def test_valid_template_definition(self):
        """Test creating a valid template definition."""
        template = PromptTemplateDefinition(
            name="test_template",
            description="Test description",
            template="Hello {{user}}!",
            variables=["user"]
        )
        
        assert template.name == "test_template"
        assert template.description == "Test description"
        assert template.template == "Hello {{user}}!"
        assert template.variables == ["user"]
    
    def test_template_without_description(self):
        """Test template can be created without description."""
        template = PromptTemplateDefinition(
            name="simple",
            template="Hello {{name}}!",
            variables=["name"]
        )
        
        assert template.name == "simple"
        assert template.description is None
    
    def test_empty_name_validation(self):
        """Test that empty name is rejected."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PromptTemplateDefinition(
                name="",
                template="Hello!",
                variables=[]
            )
    
    def test_whitespace_name_validation(self):
        """Test that whitespace-only name is rejected."""
        with pytest.raises(ValueError, match="Template name cannot be empty"):
            PromptTemplateDefinition(
                name="   ",
                template="Hello!",
                variables=[]
            )
    
    def test_empty_template_validation(self):
        """Test that empty template is rejected."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PromptTemplateDefinition(
                name="test",
                template="",
                variables=[]
            )
    
    def test_name_trimming(self):
        """Test that template name is trimmed."""
        template = PromptTemplateDefinition(
            name="  test_name  ",
            template="Hello!",
            variables=[]
        )
        
        assert template.name == "test_name"


class TestPromptTemplateManager:
    """Test PromptTemplateManager class."""
    
    @pytest.mark.asyncio
    async def test_create_template(self, template_manager, sample_template):
        """Test creating a new template."""
        created = await template_manager.create_template(sample_template)
        
        assert created.name == sample_template.name
        assert created.description == sample_template.description
        assert created.template == sample_template.template
        assert created.variables == sample_template.variables
        assert created.created_at is not None
    
    @pytest.mark.asyncio
    async def test_create_template_persists_to_database(self, template_manager, sample_template, db_session):
        """Test that created template is persisted to database."""
        await template_manager.create_template(sample_template)
        
        # Query database directly
        db_template = db_session.query(PromptTemplateModel).filter(
            PromptTemplateModel.name == sample_template.name
        ).first()
        
        assert db_template is not None
        assert db_template.name == sample_template.name
        assert db_template.template == sample_template.template
        assert db_template.variables == sample_template.variables
    
    @pytest.mark.asyncio
    async def test_create_duplicate_template_fails(self, template_manager, sample_template):
        """Test that creating duplicate template raises error."""
        await template_manager.create_template(sample_template)
        
        with pytest.raises(ValueError, match="already exists"):
            await template_manager.create_template(sample_template)
    
    @pytest.mark.asyncio
    async def test_create_template_with_mismatched_variables(self, template_manager):
        """Test that template with mismatched variables is rejected."""
        template = PromptTemplateDefinition(
            name="bad_template",
            template="Hello {{name}}!",
            variables=["name", "extra"]  # 'extra' is declared but not used
        )
        
        with pytest.raises(ValueError, match="variables mismatch"):
            await template_manager.create_template(template)
    
    @pytest.mark.asyncio
    async def test_create_template_with_undeclared_variables(self, template_manager):
        """Test that template with undeclared variables is rejected."""
        template = PromptTemplateDefinition(
            name="bad_template",
            template="Hello {{name}} and {{friend}}!",
            variables=["name"]  # 'friend' is used but not declared
        )
        
        with pytest.raises(ValueError, match="variables mismatch"):
            await template_manager.create_template(template)
    
    @pytest.mark.asyncio
    async def test_get_template(self, template_manager, sample_template):
        """Test retrieving a template by name."""
        await template_manager.create_template(sample_template)
        
        retrieved = await template_manager.get_template(sample_template.name)
        
        assert retrieved is not None
        assert retrieved.name == sample_template.name
        assert retrieved.template == sample_template.template
        assert retrieved.variables == sample_template.variables
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_template(self, template_manager):
        """Test retrieving a non-existent template returns None."""
        result = await template_manager.get_template("nonexistent")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_template_uses_cache(self, template_manager, sample_template):
        """Test that get_template uses memory cache."""
        await template_manager.create_template(sample_template)
        
        # First retrieval
        first = await template_manager.get_template(sample_template.name)
        
        # Second retrieval should use cache
        second = await template_manager.get_template(sample_template.name)
        
        assert first is second  # Same object reference
    
    @pytest.mark.asyncio
    async def test_list_templates(self, template_manager):
        """Test listing all templates."""
        # Create multiple templates
        templates = [
            PromptTemplateDefinition(
                name=f"template_{i}",
                template=f"Content {{{{var{i}}}}}",
                variables=[f"var{i}"]
            )
            for i in range(3)
        ]
        
        for template in templates:
            await template_manager.create_template(template)
        
        # List all templates
        all_templates = await template_manager.list_templates()
        
        assert len(all_templates) == 3
        assert all(t.name in [f"template_{i}" for i in range(3)] for t in all_templates)
    
    @pytest.mark.asyncio
    async def test_list_templates_empty(self, template_manager):
        """Test listing templates when none exist."""
        templates = await template_manager.list_templates()
        
        assert templates == []
    
    @pytest.mark.asyncio
    async def test_delete_template(self, template_manager, sample_template):
        """Test deleting a template."""
        await template_manager.create_template(sample_template)
        
        # Delete template
        result = await template_manager.delete_template(sample_template.name)
        
        assert result is True
        
        # Verify template is gone
        retrieved = await template_manager.get_template(sample_template.name)
        assert retrieved is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_template(self, template_manager):
        """Test deleting a non-existent template returns False."""
        result = await template_manager.delete_template("nonexistent")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_delete_template_removes_from_cache(self, template_manager, sample_template):
        """Test that deleting template removes it from cache."""
        await template_manager.create_template(sample_template)
        
        # Ensure it's in cache
        await template_manager.get_template(sample_template.name)
        assert sample_template.name in template_manager.templates
        
        # Delete template
        await template_manager.delete_template(sample_template.name)
        
        # Verify it's removed from cache
        assert sample_template.name not in template_manager.templates
    
    @pytest.mark.asyncio
    async def test_render_template(self, template_manager, sample_template):
        """Test rendering a template with variables."""
        await template_manager.create_template(sample_template)
        
        rendered = await template_manager.render_template(
            sample_template.name,
            {"name": "Alice", "platform": "AI Platform"}
        )
        
        assert rendered == "Hello Alice, welcome to AI Platform!"
    
    @pytest.mark.asyncio
    async def test_render_template_with_missing_variables(self, template_manager, sample_template):
        """Test that rendering with missing variables raises error."""
        await template_manager.create_template(sample_template)
        
        with pytest.raises(ValueError, match="Missing required variables"):
            await template_manager.render_template(
                sample_template.name,
                {"name": "Alice"}  # Missing 'platform'
            )
    
    @pytest.mark.asyncio
    async def test_render_template_with_extra_variables(self, template_manager, sample_template):
        """Test that rendering with extra variables works (extras are ignored)."""
        await template_manager.create_template(sample_template)
        
        rendered = await template_manager.render_template(
            sample_template.name,
            {
                "name": "Alice",
                "platform": "AI Platform",
                "extra": "ignored"
            }
        )
        
        assert rendered == "Hello Alice, welcome to AI Platform!"
    
    @pytest.mark.asyncio
    async def test_render_nonexistent_template(self, template_manager):
        """Test that rendering non-existent template raises error."""
        with pytest.raises(ValueError, match="not found"):
            await template_manager.render_template(
                "nonexistent",
                {"var": "value"}
            )
    
    @pytest.mark.asyncio
    async def test_render_template_with_special_characters(self, template_manager):
        """Test rendering template with special characters."""
        template = PromptTemplateDefinition(
            name="special",
            template="Email: {{email}}, Price: ${{price}}",
            variables=["email", "price"]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template(
            "special",
            {"email": "user@example.com", "price": "99.99"}
        )
        
        assert rendered == "Email: user@example.com, Price: $99.99"
    
    @pytest.mark.asyncio
    async def test_render_template_with_multiline_content(self, template_manager):
        """Test rendering template with multiline content."""
        template = PromptTemplateDefinition(
            name="multiline",
            template="""Dear {{name}},

Thank you for joining {{platform}}.

Best regards,
The Team""",
            variables=["name", "platform"]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template(
            "multiline",
            {"name": "Bob", "platform": "AI Platform"}
        )
        
        expected = """Dear Bob,

Thank you for joining AI Platform.

Best regards,
The Team"""
        
        assert rendered == expected
    
    @pytest.mark.asyncio
    async def test_template_with_no_variables(self, template_manager):
        """Test template with no variables."""
        template = PromptTemplateDefinition(
            name="static",
            template="This is a static template with no variables.",
            variables=[]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template("static", {})
        
        assert rendered == "This is a static template with no variables."
    
    @pytest.mark.asyncio
    async def test_template_with_repeated_variables(self, template_manager):
        """Test template with same variable used multiple times."""
        template = PromptTemplateDefinition(
            name="repeated",
            template="{{name}} said: 'Hello, {{name}}!'",
            variables=["name"]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template(
            "repeated",
            {"name": "Charlie"}
        )
        
        assert rendered == "Charlie said: 'Hello, Charlie!'"
    
    @pytest.mark.asyncio
    async def test_validate_template_with_invalid_syntax(self, template_manager):
        """Test that invalid template syntax is rejected."""
        template = PromptTemplateDefinition(
            name="invalid",
            template="Hello {{name}",  # Missing closing braces
            variables=["name"]
        )
        
        # This should fail during validation
        with pytest.raises(ValueError):
            await template_manager.create_template(template)


class TestTemplateVariableExtraction:
    """Test variable extraction from templates."""
    
    @pytest.mark.asyncio
    async def test_extract_single_variable(self, template_manager):
        """Test extracting a single variable."""
        template = PromptTemplateDefinition(
            name="single",
            template="Hello {{name}}!",
            variables=["name"]
        )
        
        # Should not raise error
        await template_manager.create_template(template)
    
    @pytest.mark.asyncio
    async def test_extract_multiple_variables(self, template_manager):
        """Test extracting multiple variables."""
        template = PromptTemplateDefinition(
            name="multiple",
            template="{{greeting}} {{name}}, you have {{count}} messages.",
            variables=["greeting", "name", "count"]
        )
        
        # Should not raise error
        await template_manager.create_template(template)
    
    @pytest.mark.asyncio
    async def test_extract_variables_with_underscores(self, template_manager):
        """Test extracting variables with underscores."""
        template = PromptTemplateDefinition(
            name="underscores",
            template="User: {{user_name}}, ID: {{user_id}}",
            variables=["user_name", "user_id"]
        )
        
        # Should not raise error
        await template_manager.create_template(template)
    
    @pytest.mark.asyncio
    async def test_extract_variables_with_numbers(self, template_manager):
        """Test extracting variables with numbers."""
        template = PromptTemplateDefinition(
            name="numbers",
            template="{{var1}} and {{var2}}",
            variables=["var1", "var2"]
        )
        
        # Should not raise error
        await template_manager.create_template(template)


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.mark.asyncio
    async def test_template_with_empty_variable_list(self, template_manager):
        """Test template with empty variable list but no variables in template."""
        template = PromptTemplateDefinition(
            name="no_vars",
            template="This template has no variables.",
            variables=[]
        )
        
        created = await template_manager.create_template(template)
        assert created is not None
    
    @pytest.mark.asyncio
    async def test_very_long_template_name(self, template_manager):
        """Test template with maximum length name."""
        long_name = "a" * 255
        template = PromptTemplateDefinition(
            name=long_name,
            template="Content {{var}}",
            variables=["var"]
        )
        
        created = await template_manager.create_template(template)
        assert created.name == long_name
    
    @pytest.mark.asyncio
    async def test_template_with_unicode_content(self, template_manager):
        """Test template with Unicode characters."""
        template = PromptTemplateDefinition(
            name="unicode",
            template="你好 {{name}}! Welcome to {{platform}}.",
            variables=["name", "platform"]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template(
            "unicode",
            {"name": "张三", "platform": "AI平台"}
        )
        
        assert rendered == "你好 张三! Welcome to AI平台."
    
    @pytest.mark.asyncio
    async def test_template_with_numeric_values(self, template_manager):
        """Test rendering template with numeric values."""
        template = PromptTemplateDefinition(
            name="numeric",
            template="Count: {{count}}, Price: {{price}}",
            variables=["count", "price"]
        )
        
        await template_manager.create_template(template)
        
        rendered = await template_manager.render_template(
            "numeric",
            {"count": 42, "price": 99.99}
        )
        
        assert rendered == "Count: 42, Price: 99.99"
