"""Workflow management API routes."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime

from src.workflow import WorkflowEngine, WorkflowDefinition, WorkflowNode
from src.conversation import ConversationEngine
from src.tools import ToolManager
from src.database import get_db_manager
from src.memory import MemorySystem
from src.llm import LLMClient, LLMConfig
from src.config import get_config

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


class WorkflowNodeRequest(BaseModel):
    """Workflow node request model."""
    id: str
    type: str = Field(..., description="Node type: agent, condition, or tool")
    config: Dict[str, Any] = Field(default_factory=dict)
    next_nodes: List[str] = Field(default_factory=list)


class CreateWorkflowRequest(BaseModel):
    """Create workflow request model."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    nodes: List[WorkflowNodeRequest]
    start_node: str


class WorkflowResponse(BaseModel):
    """Workflow response model."""
    id: str
    name: str
    description: str
    nodes: List[Dict[str, Any]]
    start_node: str
    created_at: float


class ExecuteWorkflowRequest(BaseModel):
    """Execute workflow request model."""
    input_data: str = Field(..., min_length=1, description="Input data for workflow")


class ExecuteWorkflowResponse(BaseModel):
    """Execute workflow response model."""
    workflow_id: str
    status: str
    result: Dict[str, Any]
    execution_time: float


def get_workflow_engine() -> WorkflowEngine:
    """Get workflow engine dependency."""
    db_manager = get_db_manager()
    config = get_config()
    
    # Initialize LLM client
    llm_dict = config.get_llm_config()
    llm_config = LLMConfig(**llm_dict)
    llm_client = LLMClient(llm_config)
    
    # Create a real SQLAlchemy Session
    db_session = db_manager.create_session()
    
    # Initialize memory system & tool manager
    memory_system = MemorySystem(db_session)
    tool_manager = ToolManager()
    
    # ConversationEngine 需要 db_session
    conversation_engine = ConversationEngine(
        llm_client=llm_client,
        tool_manager=tool_manager,
        db_session=db_session,
        memory_system=memory_system,
    )
    
    return WorkflowEngine(
        conversation_engine=conversation_engine,
        tool_manager=tool_manager,
        db_session=db_session,
    )


@router.post("", response_model=WorkflowResponse, status_code=201)
async def create_workflow(
    request: CreateWorkflowRequest,
    engine: WorkflowEngine = Depends(get_workflow_engine)
) -> WorkflowResponse:
    """
    Create a new workflow.
    
    Requirements: 11.1, 11.4
    """
    try:
        # Validate node types
        valid_types = ["agent", "condition", "tool"]
        for node in request.nodes:
            if node.type not in valid_types:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid node type '{node.type}'. Must be one of: {', '.join(valid_types)}"
                )
        
        # Validate start node exists
        node_ids = {node.id for node in request.nodes}
        if request.start_node not in node_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Start node '{request.start_node}' not found in workflow nodes"
            )
        
        # Create workflow definition
        import uuid
        workflow_id = str(uuid.uuid4())
        now = datetime.now().timestamp()
        
        nodes = [
            WorkflowNode(
                id=node.id,
                type=node.type,
                config=node.config,
                next_nodes=node.next_nodes
            )
            for node in request.nodes
        ]
        
        workflow_def = WorkflowDefinition(
            id=workflow_id,
            name=request.name,
            description=request.description,
            nodes=nodes,
            start_node=request.start_node,
            created_at=now
        )
        
        # Save workflow
        saved_workflow = await engine.save_workflow(workflow_def)
        
        return WorkflowResponse(
            id=saved_workflow.id,
            name=saved_workflow.name,
            description=saved_workflow.description,
            nodes=[node.model_dump() for node in saved_workflow.nodes],
            start_node=saved_workflow.start_node,
            created_at=saved_workflow.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create workflow: {str(e)}")


@router.get("", response_model=List[WorkflowResponse])
async def list_workflows(
    engine: WorkflowEngine = Depends(get_workflow_engine)
) -> List[WorkflowResponse]:
    """
    List all workflows.
    
    Requirements: 11.1, 11.4
    """
    try:
        workflows = await engine.list_workflows()
        
        return [
            WorkflowResponse(
                id=workflow.id,
                name=workflow.name,
                description=workflow.description,
                nodes=[node.model_dump() for node in workflow.nodes],
                start_node=workflow.start_node,
                created_at=workflow.created_at
            )
            for workflow in workflows
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list workflows: {str(e)}")


@router.post("/{workflow_id}/execute", response_model=ExecuteWorkflowResponse)
async def execute_workflow(
    workflow_id: str,
    request: ExecuteWorkflowRequest,
    engine: WorkflowEngine = Depends(get_workflow_engine)
) -> ExecuteWorkflowResponse:
    """
    Execute a workflow.
    
    Requirements: 11.1, 11.4
    """
    try:
        # Get workflow
        workflow = await engine.get_workflow(workflow_id)
        if workflow is None:
            raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
        
        # Execute workflow
        start_time = datetime.now().timestamp()
        result = await engine.execute_workflow(workflow, request.input_data)
        end_time = datetime.now().timestamp()
        
        return ExecuteWorkflowResponse(
            workflow_id=workflow_id,
            status="completed",
            result=result,
            execution_time=end_time - start_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to execute workflow: {str(e)}")
