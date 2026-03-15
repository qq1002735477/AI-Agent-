"""Unit tests for the Planner module."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from src.planning.planner import Planner, SubTask, ExecutionPlan
from langchain_core.messages import AIMessage


class TestSubTask:
    """Tests for SubTask data class"""
    
    def test_subtask_creation(self):
        """Test creating a SubTask with all fields"""
        subtask = SubTask(
            description="Test task",
            expected_output="Test output",
            dependencies=[],
            estimated_time=300
        )
        
        assert subtask.description == "Test task"
        assert subtask.expected_output == "Test output"
        assert subtask.dependencies == []
        assert subtask.status == "pending"
        assert subtask.result is None
        assert subtask.estimated_time == 300
        assert subtask.id is not None
    
    def test_subtask_with_dependencies(self):
        """Test creating a SubTask with dependencies"""
        subtask = SubTask(
            description="Dependent task",
            expected_output="Output",
            dependencies=["task-1", "task-2"],
            estimated_time=600
        )
        
        assert len(subtask.dependencies) == 2
        assert "task-1" in subtask.dependencies
        assert "task-2" in subtask.dependencies


class TestExecutionPlan:
    """Tests for ExecutionPlan data class"""
    
    def test_execution_plan_creation(self):
        """Test creating an ExecutionPlan"""
        subtasks = [
            SubTask(
                description="Task 1",
                expected_output="Output 1",
                dependencies=[],
                estimated_time=300
            ),
            SubTask(
                description="Task 2",
                expected_output="Output 2",
                dependencies=[],
                estimated_time=600
            )
        ]
        
        plan = ExecutionPlan(
            task="Main task",
            sub_tasks=subtasks,
            execution_order=[subtasks[0].id, subtasks[1].id],
            total_estimated_time=900
        )
        
        assert plan.task == "Main task"
        assert len(plan.sub_tasks) == 2
        assert len(plan.execution_order) == 2
        assert plan.total_estimated_time == 900
        assert plan.status == "pending"
        assert plan.id is not None
        assert plan.created_at > 0


class TestPlanner:
    """Tests for Planner class"""
    
    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM client"""
        llm = AsyncMock()
        return llm
    
    @pytest.fixture
    def planner(self, mock_llm):
        """Create a Planner instance with mock LLM"""
        return Planner(llm_client=mock_llm)
    
    @pytest.mark.asyncio
    async def test_create_plan_simple_task(self, planner, mock_llm):
        """Test creating a plan for a simple task"""
        # Mock LLM response
        mock_response = AIMessage(content="""
```json
{
  "sub_tasks": [
    {
      "description": "分析需求",
      "expected_output": "需求文档",
      "dependencies": [],
      "estimated_time": 300
    },
    {
      "description": "设计方案",
      "expected_output": "设计文档",
      "dependencies": [0],
      "estimated_time": 600
    }
  ]
}
```
""")
        mock_llm.ainvoke.return_value = mock_response
        
        # Create plan
        plan = await planner.create_plan("开发一个新功能")
        
        # Verify plan
        assert plan.task == "开发一个新功能"
        assert len(plan.sub_tasks) == 2
        assert plan.sub_tasks[0].description == "分析需求"
        assert plan.sub_tasks[1].description == "设计方案"
        assert plan.total_estimated_time == 900
        assert len(plan.execution_order) == 2
    
    def test_determine_execution_order_no_dependencies(self, planner):
        """Test execution order with no dependencies"""
        subtasks = [
            SubTask(id="1", description="Task 1", expected_output="Out 1", dependencies=[]),
            SubTask(id="2", description="Task 2", expected_output="Out 2", dependencies=[]),
            SubTask(id="3", description="Task 3", expected_output="Out 3", dependencies=[])
        ]
        
        order = planner._determine_execution_order(subtasks)
        
        # All tasks should be in the order (no specific order required when no dependencies)
        assert len(order) == 3
        assert set(order) == {"1", "2", "3"}
    
    def test_determine_execution_order_with_dependencies(self, planner):
        """Test execution order with dependencies"""
        subtasks = [
            SubTask(id="1", description="Task 1", expected_output="Out 1", dependencies=[]),
            SubTask(id="2", description="Task 2", expected_output="Out 2", dependencies=["1"]),
            SubTask(id="3", description="Task 3", expected_output="Out 3", dependencies=["1", "2"])
        ]
        
        order = planner._determine_execution_order(subtasks)
        
        # Task 1 must come before Task 2, and both before Task 3
        assert order.index("1") < order.index("2")
        assert order.index("2") < order.index("3")
    
    def test_dependencies_completed_all_done(self, planner):
        """Test checking dependencies when all are completed"""
        subtask = SubTask(
            description="Task",
            expected_output="Output",
            dependencies=["task-1", "task-2"]
        )
        results = {"task-1": "result1", "task-2": "result2"}
        
        assert planner._dependencies_completed(subtask, results) is True
    
    def test_dependencies_completed_some_missing(self, planner):
        """Test checking dependencies when some are missing"""
        subtask = SubTask(
            description="Task",
            expected_output="Output",
            dependencies=["task-1", "task-2"]
        )
        results = {"task-1": "result1"}
        
        assert planner._dependencies_completed(subtask, results) is False
    
    def test_dependencies_completed_no_dependencies(self, planner):
        """Test checking dependencies when there are none"""
        subtask = SubTask(
            description="Task",
            expected_output="Output",
            dependencies=[]
        )
        results = {}
        
        assert planner._dependencies_completed(subtask, results) is True
    
    def test_get_subtask_exists(self, planner):
        """Test getting a subtask that exists"""
        subtasks = [
            SubTask(id="1", description="Task 1", expected_output="Out 1"),
            SubTask(id="2", description="Task 2", expected_output="Out 2")
        ]
        plan = ExecutionPlan(
            task="Test",
            sub_tasks=subtasks,
            execution_order=["1", "2"],
            total_estimated_time=0
        )
        
        subtask = planner._get_subtask(plan, "1")
        
        assert subtask is not None
        assert subtask.id == "1"
        assert subtask.description == "Task 1"
    
    def test_get_subtask_not_exists(self, planner):
        """Test getting a subtask that doesn't exist"""
        subtasks = [
            SubTask(id="1", description="Task 1", expected_output="Out 1")
        ]
        plan = ExecutionPlan(
            task="Test",
            sub_tasks=subtasks,
            execution_order=["1"],
            total_estimated_time=0
        )
        
        subtask = planner._get_subtask(plan, "999")
        
        assert subtask is None
    
    def test_parse_subtasks_valid_json(self, planner):
        """Test parsing valid JSON response"""
        response = """
```json
{
  "sub_tasks": [
    {
      "description": "Task 1",
      "expected_output": "Output 1",
      "dependencies": [],
      "estimated_time": 300
    },
    {
      "description": "Task 2",
      "expected_output": "Output 2",
      "dependencies": [0],
      "estimated_time": 600
    }
  ]
}
```
"""
        
        subtasks = planner._parse_subtasks(response)
        
        assert len(subtasks) == 2
        assert subtasks[0].description == "Task 1"
        assert subtasks[1].description == "Task 2"
        assert len(subtasks[1].dependencies) == 1
        assert subtasks[1].dependencies[0] == subtasks[0].id
    
    def test_parse_subtasks_invalid_json(self, planner):
        """Test parsing invalid JSON response (should return fallback)"""
        response = "This is not valid JSON"
        
        subtasks = planner._parse_subtasks(response)
        
        # Should return a single fallback task
        assert len(subtasks) == 1
        assert subtasks[0].description == "执行原始任务"
    
    @pytest.mark.asyncio
    async def test_execute_plan_simple(self, planner, mock_llm):
        """Test executing a simple plan"""
        # Create a simple plan
        subtasks = [
            SubTask(id="1", description="Task 1", expected_output="Out 1", dependencies=[])
        ]
        plan = ExecutionPlan(
            task="Test task",
            sub_tasks=subtasks,
            execution_order=["1"],
            total_estimated_time=300
        )
        
        # Mock conversation engine
        mock_engine = AsyncMock()
        mock_engine.create_session.return_value = "test-session"
        mock_engine.process_message.return_value = "Task completed"
        mock_engine.sessions = {}
        
        # Execute plan
        results = await planner.execute_plan(plan, mock_engine)
        
        # Verify results
        assert "1" in results
        assert results["1"] == "Task completed"
        assert subtasks[0].status == "completed"
        assert subtasks[0].result == "Task completed"
