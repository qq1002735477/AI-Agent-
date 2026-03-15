"""端到端测试：API 端点完整性

测试所有 API 端点的功能
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch

from main import app
from src.database.connection import get_db_session


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_llm_responses():
    """模拟 LLM 响应"""
    with patch("src.llm.llm_client.LLMClient") as mock:
        mock_instance = Mock()
        mock_instance.chat = AsyncMock(return_value=Mock(content="Test response"))
        mock.return_value = mock_instance
        yield mock


@pytest.mark.e2e
class TestAPIEndpoints:
    """测试 API 端点"""
    
    def test_root_endpoint(self, client):
        """测试根端点
        
        验证需求: 14.1
        """
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "status" in data
        assert data["status"] == "running"
    
    def test_health_check_endpoint(self, client):
        """测试健康检查端点
        
        验证需求: 14.1
        """
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
    
    def test_create_agent_endpoint(self, client):
        """测试创建 Agent 端点
        
        验证需求: 2.1, 2.2, 14.1
        """
        agent_data = {
            "id": "test-api-agent",
            "name": "Test API Agent",
            "description": "Agent for API testing",
            "system_prompt": "You are a helpful assistant.",
            "temperature": 0.7,
            "max_tokens": 1000,
            "model_name": "gpt-3.5-turbo",
            "tool_ids": [],
            "memory_type": "buffer",
            "memory_capacity": 1000
        }
        
        response = client.post("/api/agents", json=agent_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == agent_data["id"]
        assert data["name"] == agent_data["name"]
    
    def test_list_agents_endpoint(self, client):
        """测试列出 Agent 端点
        
        验证需求: 2.1, 14.1
        """
        response = client.get("/api/agents")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_agent_endpoint(self, client):
        """测试获取 Agent 端点
        
        验证需求: 2.1, 14.1
        """
        # 先创建一个 Agent
        agent_data = {
            "id": "test-get-agent",
            "name": "Test Get Agent",
            "description": "Agent for get testing",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        # 获取 Agent
        response = client.get(f"/api/agents/{agent_data['id']}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == agent_data["id"]
    
    def test_update_agent_endpoint(self, client):
        """测试更新 Agent 端点
        
        验证需求: 2.5, 14.1
        """
        # 先创建一个 Agent
        agent_data = {
            "id": "test-update-agent",
            "name": "Test Update Agent",
            "description": "Original description",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        # 更新 Agent
        update_data = {
            "description": "Updated description",
            "temperature": 0.8
        }
        response = client.put(
            f"/api/agents/{agent_data['id']}",
            json=update_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["description"] == update_data["description"]
        assert data["temperature"] == update_data["temperature"]
    
    def test_delete_agent_endpoint(self, client):
        """测试删除 Agent 端点
        
        验证需求: 2.1, 14.1
        """
        # 先创建一个 Agent
        agent_data = {
            "id": "test-delete-agent",
            "name": "Test Delete Agent",
            "description": "Agent to be deleted",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        # 删除 Agent
        response = client.delete(f"/api/agents/{agent_data['id']}")
        
        assert response.status_code == 200
        
        # 验证已删除
        get_response = client.get(f"/api/agents/{agent_data['id']}")
        assert get_response.status_code == 404
    
    def test_create_session_endpoint(self, client):
        """测试创建会话端点
        
        验证需求: 1.5, 12.2, 14.1
        """
        # 先创建一个 Agent
        agent_data = {
            "id": "test-session-agent",
            "name": "Test Session Agent",
            "description": "Agent for session testing",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        # 创建会话
        session_data = {"agent_id": agent_data["id"]}
        response = client.post("/api/sessions", json=session_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert data["session_id"] is not None
    
    @pytest.mark.skip(reason="需要模拟 LLM 响应")
    def test_send_message_endpoint(self, client, mock_llm_responses):
        """测试发送消息端点
        
        验证需求: 1.1, 1.3, 14.2
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "test-message-agent",
            "name": "Test Message Agent",
            "description": "Agent for message testing",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        session_response = client.post(
            "/api/sessions",
            json={"agent_id": agent_data["id"]}
        )
        session_id = session_response.json()["session_id"]
        
        # 发送消息
        message_data = {"message": "Hello, how are you?"}
        response = client.post(
            f"/api/sessions/{session_id}/messages",
            json=message_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
    
    def test_get_session_messages_endpoint(self, client):
        """测试获取会话消息端点
        
        验证需求: 12.1, 12.3, 14.1
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "test-messages-agent",
            "name": "Test Messages Agent",
            "description": "Agent for messages testing",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        session_response = client.post(
            "/api/sessions",
            json={"agent_id": agent_data["id"]}
        )
        session_id = session_response.json()["session_id"]
        
        # 获取消息历史
        response = client.get(f"/api/sessions/{session_id}/messages")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_delete_session_endpoint(self, client):
        """测试删除会话端点
        
        验证需求: 12.6, 14.1
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "test-delete-session-agent",
            "name": "Test Delete Session Agent",
            "description": "Agent for delete session testing",
            "system_prompt": "You are helpful.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        session_response = client.post(
            "/api/sessions",
            json={"agent_id": agent_data["id"]}
        )
        session_id = session_response.json()["session_id"]
        
        # 删除会话
        response = client.delete(f"/api/sessions/{session_id}")
        
        assert response.status_code == 200
    
    def test_create_workflow_endpoint(self, client):
        """测试创建工作流端点
        
        验证需求: 11.1, 14.1
        """
        workflow_data = {
            "name": "Test Workflow",
            "description": "A test workflow",
            "nodes": [
                {
                    "id": "node_1",
                    "type": "agent",
                    "config": {"agent_id": "test-agent"},
                    "next_nodes": ["END"]
                }
            ],
            "start_node": "node_1"
        }
        
        response = client.post("/api/workflows", json=workflow_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == workflow_data["name"]
    
    def test_list_workflows_endpoint(self, client):
        """测试列出工作流端点
        
        验证需求: 11.1, 14.1
        """
        response = client.get("/api/workflows")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_plugins_endpoint(self, client):
        """测试列出插件端点
        
        验证需求: 9.5, 14.1
        """
        response = client.get("/api/plugins")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_create_template_endpoint(self, client):
        """测试创建模板端点
        
        验证需求: 10.1, 14.1
        """
        template_data = {
            "name": "test_template",
            "description": "A test template",
            "template": "Hello {{name}}, welcome to {{place}}!",
            "variables": ["name", "place"]
        }
        
        response = client.post("/api/templates", json=template_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == template_data["name"]
    
    def test_list_templates_endpoint(self, client):
        """测试列出模板端点
        
        验证需求: 10.1, 14.1
        """
        response = client.get("/api/templates")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_render_template_endpoint(self, client):
        """测试渲染模板端点
        
        验证需求: 10.4, 14.1
        """
        # 先创建模板
        template_data = {
            "name": "render_test_template",
            "description": "Template for render testing",
            "template": "Hello {{name}}!",
            "variables": ["name"]
        }
        client.post("/api/templates", json=template_data)
        
        # 渲染模板
        render_data = {"variables": {"name": "Alice"}}
        response = client.post(
            f"/api/templates/{template_data['name']}/render",
            json=render_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "rendered" in data
        assert "Alice" in data["rendered"]
    
    def test_error_handling(self, client):
        """测试错误处理
        
        验证需求: 15.3, 14.1
        """
        # 尝试获取不存在的 Agent
        response = client.get("/api/agents/nonexistent-agent")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data or "error" in data
    
    def test_validation_error(self, client):
        """测试参数验证错误
        
        验证需求: 2.2, 14.1
        """
        # 发送无效的 Agent 数据
        invalid_agent_data = {
            "id": "invalid-agent",
            "name": "Invalid Agent",
            # 缺少必需字段 system_prompt
            "temperature": 3.0,  # 超出范围
            "max_tokens": -100  # 负数
        }
        
        response = client.post("/api/agents", json=invalid_agent_data)
        
        # 应该返回验证错误
        assert response.status_code in [400, 422]
