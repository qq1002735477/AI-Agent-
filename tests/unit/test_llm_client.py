"""LLM 客户端单元测试"""
import pytest
from unittest.mock import AsyncMock, Mock, patch
from langchain_core.messages import HumanMessage, AIMessage
from src.llm.llm_client import LLMClient, LLMConfig, TokenUsage, LLMAPIError


@pytest.fixture
def llm_config():
    """测试配置"""
    return LLMConfig(
        api_base="https://api.openai.com/v1",
        api_key="test-key",
        model_name="gpt-3.5-turbo",
        temperature=0.7,
        max_tokens=2000,
        timeout=30,
        max_retries=3
    )


@pytest.fixture
def mock_chat_openai():
    """Mock ChatOpenAI"""
    with patch('src.llm.llm_client.ChatOpenAI') as mock:
        yield mock


class TestLLMConfig:
    """LLM 配置测试"""
    
    def test_config_with_valid_parameters(self):
        """测试有效配置参数"""
        config = LLMConfig(
            api_base="https://api.openai.com/v1",
            api_key="test-key",
            model_name="gpt-4",
            temperature=1.0,
            max_tokens=1000
        )
        assert config.api_base == "https://api.openai.com/v1"
        assert config.model_name == "gpt-4"
        assert config.temperature == 1.0
        assert config.max_tokens == 1000
    
    def test_config_with_default_values(self):
        """测试默认配置值"""
        config = LLMConfig(
            api_base="https://api.openai.com/v1",
            api_key="test-key"
        )
        assert config.model_name == "gpt-3.5-turbo"
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.streaming is False
        assert config.timeout == 30
        assert config.max_retries == 3
    
    def test_config_temperature_validation(self):
        """测试温度参数验证"""
        # 有效范围
        config = LLMConfig(
            api_base="https://api.openai.com/v1",
            api_key="test-key",
            temperature=0.0
        )
        assert config.temperature == 0.0
        
        config = LLMConfig(
            api_base="https://api.openai.com/v1",
            api_key="test-key",
            temperature=2.0
        )
        assert config.temperature == 2.0
        
        # 无效范围
        with pytest.raises(Exception):  # Pydantic ValidationError
            LLMConfig(
                api_base="https://api.openai.com/v1",
                api_key="test-key",
                temperature=-0.1
            )
        
        with pytest.raises(Exception):
            LLMConfig(
                api_base="https://api.openai.com/v1",
                api_key="test-key",
                temperature=2.1
            )
    
    def test_config_max_tokens_validation(self):
        """测试最大令牌数验证"""
        # 有效值
        config = LLMConfig(
            api_base="https://api.openai.com/v1",
            api_key="test-key",
            max_tokens=1
        )
        assert config.max_tokens == 1
        
        # 无效值
        with pytest.raises(Exception):
            LLMConfig(
                api_base="https://api.openai.com/v1",
                api_key="test-key",
                max_tokens=0
            )
        
        with pytest.raises(Exception):
            LLMConfig(
                api_base="https://api.openai.com/v1",
                api_key="test-key",
                max_tokens=-1
            )


class TestLLMClient:
    """LLM 客户端测试"""
    
    def test_client_initialization(self, llm_config, mock_chat_openai):
        """测试客户端初始化"""
        client = LLMClient(llm_config)
        
        # 验证 ChatOpenAI 被正确调用
        mock_chat_openai.assert_called_once()
        call_kwargs = mock_chat_openai.call_args[1]
        assert call_kwargs['base_url'] == llm_config.api_base
        assert call_kwargs['api_key'] == llm_config.api_key
        assert call_kwargs['model'] == llm_config.model_name
        assert call_kwargs['temperature'] == llm_config.temperature
        assert call_kwargs['max_tokens'] == llm_config.max_tokens
    
    @pytest.mark.asyncio
    async def test_chat_success(self, llm_config, mock_chat_openai):
        """测试成功的聊天调用"""
        # 设置 mock 响应
        mock_response = AIMessage(content="Hello! How can I help you?")
        mock_response.usage_metadata = {
            'input_tokens': 10,
            'output_tokens': 20,
            'total_tokens': 30
        }
        
        mock_instance = Mock()
        mock_instance.ainvoke = AsyncMock(return_value=mock_response)
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        response = await client.chat(messages)
        
        # 验证
        assert response.content == "Hello! How can I help you?"
        mock_instance.ainvoke.assert_called_once_with(messages)
    
    @pytest.mark.asyncio
    async def test_chat_with_tools(self, llm_config, mock_chat_openai):
        """测试带工具的聊天调用"""
        # 设置 mock
        mock_response = AIMessage(content="Using tool...")
        mock_response.usage_metadata = {
            'input_tokens': 15,
            'output_tokens': 25,
            'total_tokens': 40
        }
        
        mock_bound = Mock()
        mock_bound.ainvoke = AsyncMock(return_value=mock_response)
        
        mock_instance = Mock()
        mock_instance.bind_tools = Mock(return_value=mock_bound)
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Search for something")]
        tools = [Mock()]  # 模拟工具
        
        response = await client.chat(messages, tools=tools)
        
        # 验证
        assert response.content == "Using tool..."
        mock_instance.bind_tools.assert_called_once_with(tools)
        mock_bound.ainvoke.assert_called_once_with(messages)
    
    @pytest.mark.asyncio
    async def test_chat_with_retry(self, llm_config, mock_chat_openai):
        """测试重试机制"""
        # 设置 mock：前两次失败，第三次成功
        mock_response = AIMessage(content="Success after retry")
        mock_response.usage_metadata = {
            'input_tokens': 10,
            'output_tokens': 20,
            'total_tokens': 30
        }
        
        mock_instance = Mock()
        mock_instance.ainvoke = AsyncMock(
            side_effect=[
                Exception("Network error"),
                Exception("Timeout"),
                mock_response
            ]
        )
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        response = await client.chat(messages)
        
        # 验证重试了3次
        assert mock_instance.ainvoke.call_count == 3
        assert response.content == "Success after retry"
    
    @pytest.mark.asyncio
    async def test_chat_max_retries_exceeded(self, llm_config, mock_chat_openai):
        """测试超过最大重试次数"""
        # 设置 mock：所有尝试都失败
        mock_instance = Mock()
        mock_instance.ainvoke = AsyncMock(side_effect=Exception("Persistent error"))
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        with pytest.raises(LLMAPIError) as exc_info:
            await client.chat(messages)
        
        # 验证错误信息
        assert "failed after 3 attempts" in str(exc_info.value)
        assert mock_instance.ainvoke.call_count == 3
    
    @pytest.mark.asyncio
    async def test_chat_with_custom_parameters(self, llm_config, mock_chat_openai):
        """测试自定义参数覆盖"""
        mock_response = AIMessage(content="Response")
        mock_response.usage_metadata = {
            'input_tokens': 10,
            'output_tokens': 20,
            'total_tokens': 30
        }
        
        mock_instance = Mock()
        mock_instance.ainvoke = AsyncMock(return_value=mock_response)
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        # 使用自定义参数
        await client.chat(messages, temperature=1.5, max_tokens=500)
        
        # 验证创建了新的客户端实例（因为参数被覆盖）
        assert mock_chat_openai.call_count == 2  # 初始化 + 自定义参数
    
    @pytest.mark.asyncio
    async def test_chat_stream_success(self, llm_config, mock_chat_openai):
        """测试流式聊天成功"""
        # 设置 mock 流式响应
        async def mock_astream(messages):
            chunks = [
                AIMessage(content="Hello"),
                AIMessage(content=" "),
                AIMessage(content="World"),
                AIMessage(content="!")
            ]
            for chunk in chunks:
                yield chunk
        
        mock_instance = Mock()
        mock_instance.astream = mock_astream
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        # 收集流式响应
        chunks = []
        async for chunk in client.chat_stream(messages):
            chunks.append(chunk)
        
        # 验证
        assert chunks == ["Hello", " ", "World", "!"]
    
    @pytest.mark.asyncio
    async def test_chat_stream_error(self, llm_config, mock_chat_openai):
        """测试流式聊天错误处理"""
        # 设置 mock 抛出异常
        async def mock_astream(messages):
            raise Exception("Stream error")
            yield  # 使其成为生成器
        
        mock_instance = Mock()
        mock_instance.astream = mock_astream
        mock_chat_openai.return_value = mock_instance
        
        # 创建客户端并调用
        client = LLMClient(llm_config)
        messages = [HumanMessage(content="Hello")]
        
        with pytest.raises(LLMAPIError) as exc_info:
            async for _ in client.chat_stream(messages):
                pass
        
        assert "streaming failed" in str(exc_info.value)
    
    def test_token_usage_logging(self, llm_config, mock_chat_openai):
        """测试令牌使用记录"""
        client = LLMClient(llm_config)
        
        # 创建带使用信息的响应
        response = AIMessage(content="Test")
        response.usage_metadata = {
            'input_tokens': 100,
            'output_tokens': 200,
            'total_tokens': 300
        }
        
        # 调用内部方法
        client._log_token_usage(response)
        
        # 验证没有抛出异常（日志记录成功）
    
    def test_token_usage_without_metadata(self, llm_config, mock_chat_openai):
        """测试没有使用信息的响应"""
        client = LLMClient(llm_config)
        
        # 创建不带使用信息的响应
        response = AIMessage(content="Test")
        
        # 调用内部方法（不应抛出异常）
        client._log_token_usage(response)
    
    def test_get_client(self, llm_config, mock_chat_openai):
        """测试获取底层客户端"""
        mock_instance = Mock()
        mock_chat_openai.return_value = mock_instance
        
        client = LLMClient(llm_config)
        underlying_client = client.get_client()
        
        assert underlying_client == mock_instance


class TestTokenUsage:
    """令牌使用统计测试"""
    
    def test_token_usage_creation(self):
        """测试创建令牌使用统计"""
        usage = TokenUsage(
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300
        )
        
        assert usage.prompt_tokens == 100
        assert usage.completion_tokens == 200
        assert usage.total_tokens == 300
    
    def test_token_usage_validation(self):
        """测试令牌使用统计验证"""
        # 有效值
        usage = TokenUsage(
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0
        )
        assert usage.total_tokens == 0
        
        # Pydantic 会自动验证类型
        with pytest.raises(Exception):
            TokenUsage(
                prompt_tokens="invalid",
                completion_tokens=200,
                total_tokens=300
            )


class TestLLMAPIError:
    """LLM API 错误测试"""
    
    def test_error_creation(self):
        """测试错误创建"""
        error = LLMAPIError("Test error message")
        assert str(error) == "Test error message"
    
    def test_error_inheritance(self):
        """测试错误继承"""
        error = LLMAPIError("Test")
        assert isinstance(error, Exception)
