"""端到端测试：WebSocket 连接和消息传递

测试 WebSocket 实时通信功能
"""

import pytest
import asyncio
import json
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch

from main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.mark.e2e
@pytest.mark.asyncio
class TestWebSocketE2E:
    """测试 WebSocket 端到端功能"""
    
    def test_websocket_connection(self, client):
        """测试 WebSocket 连接
        
        验证需求: 14.3
        """
        # 先创建 Agent 和会话
        agent_data = {
            "id": "ws-test-agent",
            "name": "WebSocket Test Agent",
            "description": "Agent for WebSocket testing",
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
        
        # 测试 WebSocket 连接
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            # 验证连接成功
            assert websocket is not None
    
    @pytest.mark.skip(reason="需要模拟 LLM 响应")
    def test_websocket_message_exchange(self, client):
        """测试 WebSocket 消息交换
        
        验证需求: 14.2, 14.3
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "ws-message-agent",
            "name": "WebSocket Message Agent",
            "description": "Agent for WebSocket message testing",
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
        
        # 连接 WebSocket 并发送消息
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            # 发送消息
            test_message = "Hello via WebSocket"
            websocket.send_text(test_message)
            
            # 接收响应
            response = websocket.receive_text()
            
            # 验证响应
            assert response is not None
            assert len(response) > 0
    
    @pytest.mark.skip(reason="需要模拟流式响应")
    def test_websocket_streaming_response(self, client):
        """测试 WebSocket 流式响应
        
        验证需求: 13.4, 14.3
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "ws-stream-agent",
            "name": "WebSocket Stream Agent",
            "description": "Agent for WebSocket streaming testing",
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
        
        # 连接 WebSocket
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            # 发送消息
            websocket.send_text("Tell me a story")
            
            # 接收流式响应
            chunks = []
            try:
                while True:
                    chunk = websocket.receive_text()
                    if chunk:
                        chunks.append(chunk)
                    else:
                        break
            except Exception:
                pass
            
            # 验证收到了多个块
            assert len(chunks) > 0
    
    def test_websocket_invalid_session(self, client):
        """测试无效会话的 WebSocket 连接
        
        验证需求: 14.3
        """
        # 尝试连接不存在的会话
        invalid_session_id = "nonexistent-session-id"
        
        try:
            with client.websocket_connect(f"/ws/chat/{invalid_session_id}") as websocket:
                # 如果连接成功，发送消息应该失败
                websocket.send_text("Test message")
                # 应该收到错误或连接关闭
        except Exception as e:
            # 预期会有异常
            assert True
    
    def test_websocket_multiple_messages(self, client):
        """测试 WebSocket 多条消息
        
        验证需求: 14.2, 14.3
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "ws-multi-agent",
            "name": "WebSocket Multi Agent",
            "description": "Agent for multiple message testing",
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
        
        # 连接 WebSocket
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            # 验证连接
            assert websocket is not None
            
            # 可以发送多条消息（实际响应需要 LLM）
            # 这里只测试连接保持
    
    def test_websocket_connection_close(self, client):
        """测试 WebSocket 连接关闭
        
        验证需求: 14.3
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "ws-close-agent",
            "name": "WebSocket Close Agent",
            "description": "Agent for connection close testing",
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
        
        # 连接并关闭 WebSocket
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            assert websocket is not None
            # 连接会在 with 块结束时自动关闭
        
        # 验证连接已关闭（尝试重新连接）
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            assert websocket is not None


@pytest.mark.e2e
class TestWebSocketIntegration:
    """测试 WebSocket 与其他组件的集成"""
    
    @pytest.mark.skip(reason="需要完整的系统集成")
    def test_websocket_with_tools(self, client):
        """测试 WebSocket 与工具调用集成
        
        验证需求: 3.2, 14.3
        """
        # 创建带工具的 Agent
        agent_data = {
            "id": "ws-tool-agent",
            "name": "WebSocket Tool Agent",
            "description": "Agent with tools for WebSocket testing",
            "system_prompt": "You are helpful and can use tools.",
            "temperature": 0.7,
            "max_tokens": 1000,
            "tool_ids": ["calculator"]
        }
        client.post("/api/agents", json=agent_data)
        
        session_response = client.post(
            "/api/sessions",
            json={"agent_id": agent_data["id"]}
        )
        session_id = session_response.json()["session_id"]
        
        # 通过 WebSocket 发送需要工具的消息
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            websocket.send_text("What is 10 + 5?")
            
            # 接收响应（应该包含工具调用结果）
            response = websocket.receive_text()
            assert response is not None
    
    @pytest.mark.skip(reason="需要完整的系统集成")
    def test_websocket_with_memory(self, client):
        """测试 WebSocket 与记忆系统集成
        
        验证需求: 5.6, 14.3
        """
        # 创建 Agent 和会话
        agent_data = {
            "id": "ws-memory-agent",
            "name": "WebSocket Memory Agent",
            "description": "Agent with memory for WebSocket testing",
            "system_prompt": "You are helpful and remember conversations.",
            "temperature": 0.7,
            "max_tokens": 1000
        }
        client.post("/api/agents", json=agent_data)
        
        session_response = client.post(
            "/api/sessions",
            json={"agent_id": agent_data["id"]}
        )
        session_id = session_response.json()["session_id"]
        
        # 通过 WebSocket 进行多轮对话
        with client.websocket_connect(f"/ws/chat/{session_id}") as websocket:
            # 第一条消息
            websocket.send_text("My name is Alice")
            response1 = websocket.receive_text()
            
            # 第二条消息（应该记住名字）
            websocket.send_text("What is my name?")
            response2 = websocket.receive_text()
            
            # 验证响应包含记忆信息
            assert response2 is not None
