"""Example usage of the Prompt Template Manager."""

import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base
from src.prompt_template import PromptTemplateDefinition, PromptTemplateManager


async def main():
    """Demonstrate prompt template manager usage."""
    
    # Setup database
    engine = create_engine("sqlite:///example_templates.db")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Create template manager
    manager = PromptTemplateManager(session)
    
    print("=== Prompt Template Manager Example ===\n")
    
    # 1. Create a greeting template
    print("1. Creating a greeting template...")
    greeting_template = PromptTemplateDefinition(
        name="greeting",
        description="A friendly greeting template",
        template="Hello {{name}}, welcome to {{platform}}!",
        variables=["name", "platform"]
    )
    
    await manager.create_template(greeting_template)
    print(f"   ✓ Created template: {greeting_template.name}\n")
    
    # 2. Create an email template
    print("2. Creating an email template...")
    email_template = PromptTemplateDefinition(
        name="welcome_email",
        description="Welcome email template",
        template="""Dear {{user_name}},

Thank you for joining {{service_name}}!

We're excited to have you on board. Here are your account details:
- Username: {{username}}
- Email: {{email}}

Best regards,
The {{service_name}} Team""",
        variables=["user_name", "service_name", "username", "email"]
    )
    
    await manager.create_template(email_template)
    print(f"   ✓ Created template: {email_template.name}\n")
    
    # 3. Create a task prompt template
    print("3. Creating a task prompt template...")
    task_template = PromptTemplateDefinition(
        name="task_prompt",
        description="AI agent task prompt",
        template="""You are an AI assistant helping with {{task_type}}.

Context: {{context}}

Task: {{task_description}}

Please provide a detailed response.""",
        variables=["task_type", "context", "task_description"]
    )
    
    await manager.create_template(task_template)
    print(f"   ✓ Created template: {task_template.name}\n")
    
    # 4. List all templates
    print("4. Listing all templates...")
    all_templates = await manager.list_templates()
    print(f"   Found {len(all_templates)} templates:")
    for template in all_templates:
        print(f"   - {template.name}: {template.description}")
    print()
    
    # 5. Render the greeting template
    print("5. Rendering greeting template...")
    rendered_greeting = await manager.render_template(
        "greeting",
        {
            "name": "Alice",
            "platform": "AI Agent Learning Platform"
        }
    )
    print(f"   Rendered: {rendered_greeting}\n")
    
    # 6. Render the email template
    print("6. Rendering email template...")
    rendered_email = await manager.render_template(
        "welcome_email",
        {
            "user_name": "Bob Smith",
            "service_name": "AI Platform",
            "username": "bob_smith",
            "email": "bob@example.com"
        }
    )
    print(f"   Rendered:\n{rendered_email}\n")
    
    # 7. Render the task prompt template
    print("7. Rendering task prompt template...")
    rendered_task = await manager.render_template(
        "task_prompt",
        {
            "task_type": "data analysis",
            "context": "The user has uploaded a CSV file with sales data",
            "task_description": "Analyze the sales trends and provide insights"
        }
    )
    print(f"   Rendered:\n{rendered_task}\n")
    
    # 8. Demonstrate error handling - missing variables
    print("8. Testing error handling (missing variables)...")
    try:
        await manager.render_template(
            "greeting",
            {"name": "Charlie"}  # Missing 'platform'
        )
    except ValueError as e:
        print(f"   ✓ Caught expected error: {e}\n")
    
    # 9. Demonstrate error handling - template not found
    print("9. Testing error handling (template not found)...")
    try:
        await manager.render_template(
            "nonexistent_template",
            {}
        )
    except ValueError as e:
        print(f"   ✓ Caught expected error: {e}\n")
    
    # 10. Delete a template
    print("10. Deleting greeting template...")
    deleted = await manager.delete_template("greeting")
    print(f"   ✓ Template deleted: {deleted}\n")
    
    # 11. Verify deletion
    print("11. Verifying deletion...")
    remaining_templates = await manager.list_templates()
    print(f"   Remaining templates: {len(remaining_templates)}")
    for template in remaining_templates:
        print(f"   - {template.name}")
    
    print("\n=== Example completed successfully! ===")
    
    # Cleanup
    session.close()


if __name__ == "__main__":
    asyncio.run(main())
