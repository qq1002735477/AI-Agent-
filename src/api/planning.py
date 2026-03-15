"""Planning and reflection API routes."""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from datetime import datetime

from src.planning import Planner, ExecutionPlan, SubTask
from src.reflection import ReflectionEngine, ReflectionRecord
from src.conversation import ConversationEngine
from src.llm import LLMClient, LLMConfig
from src.memory import MemorySystem
from src.tools import ToolManager
from src.database import get_db_manager
from src.config import get_config

router = APIRouter(prefix="/api", tags=["planning", "reflection"])


class CreatePlanRequest(BaseModel):
    """Create plan request model."""
    task: str = Field(..., min_length=1, description="Task description to plan")


class SubTaskResponse(BaseModel):
    """Sub-task response model."""
    id: str
    description: str
    expected_output: str
    dependencies: List[str]
    status: str
    result: Any = None
    estimated_time: int


class PlanResponse(BaseModel):
    """Plan response model."""
    id: str
    task: str
    sub_tasks: List[SubTaskResponse]
    execution_order: List[str]
    total_estimated_time: int
    status: str
    created_at: float


class ExecutePlanResponse(BaseModel):
    """Execute plan response model."""
    plan_id: str
    status: str
    results: Dict[str, Any]
    execution_time: float


class ReflectionResponse(BaseModel):
    """Reflection response model."""
    id: str
    task: str
    execution_result: Dict[str, Any]
    success_score: float
    identified_issues: List[str]
    improvement_suggestions: List[str]
    timestamp: float
    effectiveness_score: float


def get_planner() -> Planner:
    """Get planner dependency."""
    config = get_config()
    llm_dict = config.get_llm_config()
    llm_config = LLMConfig(**llm_dict)
    llm_client = LLMClient(llm_config)
    return Planner(llm_client)


def get_reflection_engine() -> ReflectionEngine:
    """Get reflection engine dependency."""
    config = get_config()
    llm_dict = config.get_llm_config()
    llm_config = LLMConfig(**llm_dict)
    llm_client = LLMClient(llm_config)
    
    db_manager = get_db_manager()
    memory_system = MemorySystem(db_manager.get_session())
    
    return ReflectionEngine(llm_client, memory_system)


def get_conversation_engine() -> ConversationEngine:
    """Get conversation engine dependency."""
    db_manager = get_db_manager()
    config = get_config()
    
    llm_dict = config.get_llm_config()
    llm_config = LLMConfig(**llm_dict)
    llm_client = LLMClient(llm_config)
    
    memory_system = MemorySystem(db_manager.create_session())
    tool_manager = ToolManager()
    
    return ConversationEngine(
        llm_client=llm_client,
        memory_system=memory_system,
        tool_manager=tool_manager
    )


@router.post("/planning/create", response_model=PlanResponse, status_code=201)
async def create_plan(
    request: CreatePlanRequest,
    planner: Planner = Depends(get_planner)
) -> PlanResponse:
    """
    Create an execution plan for a task.
    
    Requirements: 6.1, 6.6, 7.8
    """
    try:
        # Create plan
        plan = await planner.create_plan(request.task)
        
        return PlanResponse(
            id=plan.id,
            task=plan.task,
            sub_tasks=[
                SubTaskResponse(
                    id=st.id,
                    description=st.description,
                    expected_output=st.expected_output,
                    dependencies=st.dependencies,
                    status=st.status,
                    result=st.result,
                    estimated_time=st.estimated_time
                )
                for st in plan.sub_tasks
            ],
            execution_order=plan.execution_order,
            total_estimated_time=plan.total_estimated_time,
            status=plan.status,
            created_at=plan.created_at
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create plan: {str(e)}")


@router.post("/planning/{plan_id}/execute", response_model=ExecutePlanResponse)
async def execute_plan(
    plan_id: str,
    planner: Planner = Depends(get_planner),
    engine: ConversationEngine = Depends(get_conversation_engine)
) -> ExecutePlanResponse:
    """
    Execute a plan.
    
    Requirements: 6.1, 6.6, 7.8
    """
    try:
        # Get plan
        plan = await planner.get_plan(plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")
        
        # Execute plan
        start_time = datetime.now().timestamp()
        results = await planner.execute_plan(plan, engine)
        end_time = datetime.now().timestamp()
        
        return ExecutePlanResponse(
            plan_id=plan_id,
            status="completed",
            results=results,
            execution_time=end_time - start_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to execute plan: {str(e)}")


@router.get("/reflections", response_model=List[ReflectionResponse])
async def get_reflections(
    task_query: Optional[str] = Query(None, description="Filter reflections by task query"),
    engine: ReflectionEngine = Depends(get_reflection_engine)
) -> List[ReflectionResponse]:
    """
    Get reflection records.
    
    Requirements: 6.1, 6.6, 7.8
    """
    try:
        if task_query:
            # Retrieve relevant reflections
            reflections = await engine.retrieve_relevant_reflections(task_query)
        else:
            # Get all reflections
            reflections = await engine.get_all_reflections()
        
        return [
            ReflectionResponse(
                id=reflection.id,
                task=reflection.task,
                execution_result=reflection.execution_result,
                success_score=reflection.success_score,
                identified_issues=reflection.identified_issues,
                improvement_suggestions=reflection.improvement_suggestions,
                timestamp=reflection.timestamp,
                effectiveness_score=reflection.effectiveness_score
            )
            for reflection in reflections
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get reflections: {str(e)}")
