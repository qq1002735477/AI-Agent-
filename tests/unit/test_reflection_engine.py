"""反思引擎单元测试"""
import pytest
import json
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import AIMessage
from src.reflection.reflection_engine import ReflectionRecord, ReflectionEngine
from src.llm.llm_client import LLMClient, LLMAPIError


class TestReflectionRecord:
    """ReflectionRecord 数据类测试"""
    
    def test_create_reflection_record_with_defaults(self):
        """测试创建反思记录（使用默认值）"""
        record = ReflectionRecord(
            task="测试任务",
            execution_result={"status": "success"},
            success_score=0.8
        )
        
        assert record.task == "测试任务"
        assert record.execution_result == {"status": "success"}
        assert record.success_score == 0.8
        assert record.identified_issues == []
        assert record.improvement_suggestions == []
        assert record.effectiveness_score == 0.0
        assert isinstance(record.id, str)
        assert len(record.id) > 0
        assert isinstance(record.timestamp, float)
    
    def test_create_reflection_record_with_all_fields(self):
        """测试创建反思记录（所有字段）"""
        record = ReflectionRecord(
            id="test-id",
            task="测试任务",
            execution_result={"status": "success", "output": "result"},
            success_score=0.9,
            identified_issues=["问题1", "问题2"],
            improvement_suggestions=["建议1", "建议2"],
            timestamp=1234567890.0,
            effectiveness_score=0.7,
            metadata={"key": "value"}
        )
        
        assert record.id == "test-id"
        assert record.task == "测试任务"
        assert len(record.identified_issues) == 2
        assert len(record.improvement_suggestions) == 2
        assert record.effectiveness_score == 0.7
        assert record.metadata == {"key": "value"}
    
    def test_success_score_validation(self):
        """测试成功评分验证"""
        # 有效范围
        record = ReflectionRecord(
            task="测试",
            execution_result={},
            success_score=0.0
        )
        assert record.success_score == 0.0
        
        record = ReflectionRecord(
            task="测试",
            execution_result={},
            success_score=1.0
        )
        assert record.success_score == 1.0
        
        # 无效范围应该抛出验证错误
        with pytest.raises(Exception):  # Pydantic ValidationError
            ReflectionRecord(
                task="测试",
                execution_result={},
                success_score=-0.1
            )
        
        with pytest.raises(Exception):
            ReflectionRecord(
                task="测试",
                execution_result={},
                success_score=1.1
            )


class TestReflectionEngine:
    """ReflectionEngine 测试"""
    
    @pytest.fixture
    def mock_llm_client(self):
        """Mock LLM 客户端"""
        client = Mock(spec=LLMClient)
        client.chat = AsyncMock()
        return client
    
    @pytest.fixture
    def mock_memory_system(self):
        """Mock 记忆系统"""
        memory = Mock()
        memory.add_long_term_memory = AsyncMock()
        memory.retrieve_relevant_memories = AsyncMock()
        return memory
    
    @pytest.fixture
    def engine(self, mock_llm_client):
        """反思引擎实例"""
        return ReflectionEngine(llm_client=mock_llm_client)
    
    @pytest.fixture
    def engine_with_memory(self, mock_llm_client, mock_memory_system):
        """带记忆系统的反思引擎实例"""
        return ReflectionEngine(
            llm_client=mock_llm_client,
            memory_system=mock_memory_system
        )
    
    @pytest.mark.asyncio
    async def test_reflect_on_task_success(self, engine, mock_llm_client):
        """测试任务反思成功"""
        # 模拟 LLM 响应
        llm_response = AIMessage(content=json.dumps({
            "success_score": 0.85,
            "identified_issues": ["问题1", "问题2"],
            "improvement_suggestions": ["建议1", "建议2", "建议3"]
        }))
        mock_llm_client.chat.return_value = llm_response
        
        # 执行反思
        task = "完成用户注册功能"
        execution_result = {
            "status": "success",
            "time_taken": 120,
            "errors": []
        }
        
        reflection = await engine.reflect_on_task(task, execution_result)
        
        # 验证结果
        assert reflection.task == task
        assert reflection.execution_result == execution_result
        assert reflection.success_score == 0.85
        assert len(reflection.identified_issues) == 2
        assert len(reflection.improvement_suggestions) == 3
        assert reflection.id in engine.reflections
        
        # 验证 LLM 被调用
        mock_llm_client.chat.assert_called_once()
        call_args = mock_llm_client.chat.call_args
        messages = call_args[0][0]
        assert len(messages) == 2  # system + user message
    
    @pytest.mark.asyncio
    async def test_reflect_on_task_with_markdown_json(self, engine, mock_llm_client):
        """测试解析 Markdown 格式的 JSON 响应"""
        # 模拟 LLM 返回 markdown 代码块
        llm_response = AIMessage(content="""```json
{
    "success_score": 0.75,
    "identified_issues": ["性能问题"],
    "improvement_suggestions": ["优化查询"]
}
```""")
        mock_llm_client.chat.return_value = llm_response
        
        reflection = await engine.reflect_on_task("测试任务", {"status": "ok"})
        
        assert reflection.success_score == 0.75
        assert len(reflection.identified_issues) == 1
        assert len(reflection.improvement_suggestions) == 1
    
    @pytest.mark.asyncio
    async def test_reflect_on_task_stores_to_memory(
        self,
        engine_with_memory,
        mock_llm_client,
        mock_memory_system
    ):
        """测试反思记录存储到记忆系统"""
        llm_response = AIMessage(content=json.dumps({
            "success_score": 0.9,
            "identified_issues": [],
            "improvement_suggestions": ["建议1"]
        }))
        mock_llm_client.chat.return_value = llm_response
        
        reflection = await engine_with_memory.reflect_on_task(
            "测试任务",
            {"status": "success"}
        )
        
        # 验证记忆系统被调用
        mock_memory_system.add_long_term_memory.assert_called_once()
        call_args = mock_memory_system.add_long_term_memory.call_args
        
        assert call_args[1]["session_id"] == "reflection"
        assert call_args[1]["memory_type"] == "reflection"
        assert "任务反思记录" in call_args[1]["content"]
        assert call_args[1]["metadata"]["reflection_id"] == reflection.id
    
    @pytest.mark.asyncio
    async def test_reflect_on_task_handles_invalid_json(self, engine, mock_llm_client):
        """测试处理无效 JSON 响应"""
        # 模拟 LLM 返回无效 JSON
        llm_response = AIMessage(content="这不是有效的 JSON")
        mock_llm_client.chat.return_value = llm_response
        
        reflection = await engine.reflect_on_task("测试任务", {"status": "ok"})
        
        # 应该返回默认值
        assert reflection.success_score == 0.5
        assert "无法解析 LLM 响应" in reflection.identified_issues
    
    @pytest.mark.asyncio
    async def test_reflect_on_task_handles_llm_error(self, engine, mock_llm_client):
        """测试处理 LLM 调用错误"""
        mock_llm_client.chat.side_effect = LLMAPIError("API 调用失败")
        
        with pytest.raises(LLMAPIError):
            await engine.reflect_on_task("测试任务", {"status": "ok"})
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_reflections_with_memory(
        self,
        engine_with_memory,
        mock_memory_system
    ):
        """测试使用记忆系统检索相关反思"""
        # 添加一些反思记录
        reflection1 = ReflectionRecord(
            id="ref1",
            task="用户登录功能",
            execution_result={},
            success_score=0.8
        )
        reflection2 = ReflectionRecord(
            id="ref2",
            task="用户注册功能",
            execution_result={},
            success_score=0.9
        )
        engine_with_memory.reflections["ref1"] = reflection1
        engine_with_memory.reflections["ref2"] = reflection2
        
        # 模拟记忆系统返回
        mock_memory = Mock()
        mock_memory.metadata = {
            "type": "reflection",
            "reflection_id": "ref1"
        }
        mock_memory_system.retrieve_relevant_memories.return_value = [mock_memory]
        
        # 检索相关反思
        results = await engine_with_memory.retrieve_relevant_reflections(
            "用户登录",
            top_k=3
        )
        
        assert len(results) == 1
        assert results[0].id == "ref1"
        mock_memory_system.retrieve_relevant_memories.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_reflections_without_memory(self, engine):
        """测试不使用记忆系统检索相关反思（简单匹配）"""
        # 添加一些反思记录
        reflection1 = ReflectionRecord(
            id="ref1",
            task="用户登录功能实现",
            execution_result={},
            success_score=0.8
        )
        reflection2 = ReflectionRecord(
            id="ref2",
            task="数据库优化",
            execution_result={},
            success_score=0.9
        )
        reflection3 = ReflectionRecord(
            id="ref3",
            task="用户登录界面设计",
            execution_result={},
            success_score=0.7
        )
        
        engine.reflections["ref1"] = reflection1
        engine.reflections["ref2"] = reflection2
        engine.reflections["ref3"] = reflection3
        
        # 检索相关反思
        results = await engine.retrieve_relevant_reflections("用户登录", top_k=2)
        
        # 应该返回包含"用户登录"的记录
        assert len(results) <= 2
        assert all("用户登录" in r.task for r in results)
    
    @pytest.mark.asyncio
    async def test_update_suggestion_effectiveness_success(self, engine):
        """测试更新改进建议有效性评分"""
        # 创建反思记录
        reflection = ReflectionRecord(
            id="ref1",
            task="测试任务",
            execution_result={},
            success_score=0.8,
            effectiveness_score=0.5
        )
        engine.reflections["ref1"] = reflection
        
        # 更新有效性评分
        await engine.update_suggestion_effectiveness("ref1", 0.9)
        
        assert engine.reflections["ref1"].effectiveness_score == 0.9
    
    @pytest.mark.asyncio
    async def test_update_suggestion_effectiveness_invalid_id(self, engine):
        """测试更新不存在的反思记录"""
        with pytest.raises(ValueError, match="not found"):
            await engine.update_suggestion_effectiveness("nonexistent", 0.8)
    
    @pytest.mark.asyncio
    async def test_update_suggestion_effectiveness_invalid_score(self, engine):
        """测试使用无效评分更新"""
        reflection = ReflectionRecord(
            id="ref1",
            task="测试任务",
            execution_result={},
            success_score=0.8
        )
        engine.reflections["ref1"] = reflection
        
        with pytest.raises(ValueError, match="must be between 0 and 1"):
            await engine.update_suggestion_effectiveness("ref1", 1.5)
        
        with pytest.raises(ValueError, match="must be between 0 and 1"):
            await engine.update_suggestion_effectiveness("ref1", -0.1)
    
    def test_get_reflection_exists(self, engine):
        """测试获取存在的反思记录"""
        reflection = ReflectionRecord(
            id="ref1",
            task="测试任务",
            execution_result={},
            success_score=0.8
        )
        engine.reflections["ref1"] = reflection
        
        result = engine.get_reflection("ref1")
        assert result is not None
        assert result.id == "ref1"
    
    def test_get_reflection_not_exists(self, engine):
        """测试获取不存在的反思记录"""
        result = engine.get_reflection("nonexistent")
        assert result is None
    
    def test_list_reflections_no_filter(self, engine):
        """测试列出所有反思记录"""
        # 添加多个反思记录
        for i in range(5):
            reflection = ReflectionRecord(
                id=f"ref{i}",
                task=f"任务{i}",
                execution_result={},
                success_score=0.5 + i * 0.1,
                timestamp=1000000000.0 + i
            )
            engine.reflections[f"ref{i}"] = reflection
        
        results = engine.list_reflections()
        
        assert len(results) == 5
        # 应该按时间戳降序排序
        assert results[0].id == "ref4"
        assert results[-1].id == "ref0"
    
    def test_list_reflections_with_task_query(self, engine):
        """测试使用任务查询过滤"""
        reflection1 = ReflectionRecord(
            id="ref1",
            task="用户登录功能",
            execution_result={},
            success_score=0.8
        )
        reflection2 = ReflectionRecord(
            id="ref2",
            task="数据库优化",
            execution_result={},
            success_score=0.9
        )
        engine.reflections["ref1"] = reflection1
        engine.reflections["ref2"] = reflection2
        
        results = engine.list_reflections(task_query="登录")
        
        assert len(results) == 1
        assert results[0].id == "ref1"
    
    def test_list_reflections_with_min_success_score(self, engine):
        """测试使用最小成功评分过滤"""
        reflection1 = ReflectionRecord(
            id="ref1",
            task="任务1",
            execution_result={},
            success_score=0.6
        )
        reflection2 = ReflectionRecord(
            id="ref2",
            task="任务2",
            execution_result={},
            success_score=0.9
        )
        engine.reflections["ref1"] = reflection1
        engine.reflections["ref2"] = reflection2
        
        results = engine.list_reflections(min_success_score=0.8)
        
        assert len(results) == 1
        assert results[0].id == "ref2"
    
    def test_list_reflections_with_limit(self, engine):
        """测试限制返回数量"""
        for i in range(10):
            reflection = ReflectionRecord(
                id=f"ref{i}",
                task=f"任务{i}",
                execution_result={},
                success_score=0.8
            )
            engine.reflections[f"ref{i}"] = reflection
        
        results = engine.list_reflections(limit=5)
        
        assert len(results) == 5
    
    def test_parse_reflection_response_valid_json(self, engine):
        """测试解析有效 JSON 响应"""
        response = json.dumps({
            "success_score": 0.85,
            "identified_issues": ["问题1"],
            "improvement_suggestions": ["建议1"]
        })
        
        result = engine._parse_reflection_response(response)
        
        assert result["success_score"] == 0.85
        assert len(result["identified_issues"]) == 1
        assert len(result["improvement_suggestions"]) == 1
    
    def test_parse_reflection_response_with_markdown(self, engine):
        """测试解析 Markdown 代码块中的 JSON"""
        response = """```json
{
    "success_score": 0.75,
    "identified_issues": ["问题1"],
    "improvement_suggestions": ["建议1"]
}
```"""
        
        result = engine._parse_reflection_response(response)
        
        assert result["success_score"] == 0.75
    
    def test_parse_reflection_response_missing_fields(self, engine):
        """测试解析缺少字段的 JSON"""
        response = json.dumps({
            "success_score": 0.8
            # 缺少 identified_issues 和 improvement_suggestions
        })
        
        result = engine._parse_reflection_response(response)
        
        assert result["success_score"] == 0.8
        assert result["identified_issues"] == []
        assert result["improvement_suggestions"] == []
    
    def test_parse_reflection_response_out_of_range_score(self, engine):
        """测试解析超出范围的评分"""
        response = json.dumps({
            "success_score": 1.5,
            "identified_issues": [],
            "improvement_suggestions": []
        })
        
        result = engine._parse_reflection_response(response)
        
        # 应该被限制在 [0, 1] 范围内
        assert result["success_score"] == 1.0
    
    def test_parse_reflection_response_invalid_json(self, engine):
        """测试解析无效 JSON"""
        response = "这不是有效的 JSON"
        
        result = engine._parse_reflection_response(response)
        
        # 应该返回默认值
        assert result["success_score"] == 0.5
        assert "无法解析 LLM 响应" in result["identified_issues"]


class TestReflectionEngineEdgeCases:
    """反思引擎边缘情况测试"""
    
    @pytest.fixture
    def mock_llm_client(self):
        """Mock LLM 客户端"""
        client = Mock(spec=LLMClient)
        client.chat = AsyncMock()
        return client
    
    @pytest.fixture
    def engine(self, mock_llm_client):
        """反思引擎实例"""
        return ReflectionEngine(llm_client=mock_llm_client)
    
    @pytest.mark.asyncio
    async def test_reflect_on_empty_task(self, engine, mock_llm_client):
        """测试空任务描述"""
        llm_response = AIMessage(content=json.dumps({
            "success_score": 0.5,
            "identified_issues": [],
            "improvement_suggestions": []
        }))
        mock_llm_client.chat.return_value = llm_response
        
        reflection = await engine.reflect_on_task("", {})
        
        assert reflection.task == ""
        assert isinstance(reflection, ReflectionRecord)
    
    @pytest.mark.asyncio
    async def test_reflect_on_empty_execution_result(self, engine, mock_llm_client):
        """测试空执行结果"""
        llm_response = AIMessage(content=json.dumps({
            "success_score": 0.5,
            "identified_issues": [],
            "improvement_suggestions": []
        }))
        mock_llm_client.chat.return_value = llm_response
        
        reflection = await engine.reflect_on_task("测试任务", {})
        
        assert reflection.execution_result == {}
    
    @pytest.mark.asyncio
    async def test_retrieve_reflections_empty_database(self, engine):
        """测试从空数据库检索"""
        results = await engine.retrieve_relevant_reflections("任何任务")
        
        assert results == []
    
    def test_list_reflections_empty_database(self, engine):
        """测试列出空数据库"""
        results = engine.list_reflections()
        
        assert results == []
