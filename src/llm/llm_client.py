"""LLM 客户端实现"""
import asyncio
from typing import List, Optional, Any, AsyncIterator
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, AIMessage
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LLMConfig(BaseModel):
    """LLM 配置"""
    api_base: str
    api_key: str
    model_name: str = "gpt-3.5-turbo"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, gt=0)
    streaming: bool = False
    timeout: int = Field(default=30, gt=0)
    max_retries: int = Field(default=3, ge=1)


class TokenUsage(BaseModel):
    """令牌使用统计"""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class LLMAPIError(Exception):
    """LLM API 错误"""
    pass


class LLMClient:
    """LLM 客户端"""
    
    def __init__(self, config: LLMConfig):
        """
        初始化 LLM 客户端
        
        Args:
            config: LLM 配置
        """
        self.config = config
        self.client = ChatOpenAI(
            base_url=config.api_base,
            api_key=config.api_key,
            model=config.model_name,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            streaming=config.streaming,
            timeout=config.timeout
        )
        logger.info(
            f"LLM 客户端初始化完成",
            extra={
                "model": config.model_name,
                "api_base": config.api_base,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens
            }
        )
    
    async def chat(
        self,
        messages: List[BaseMessage],
        tools: Optional[List[Any]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AIMessage:
        """
        发送聊天请求（非流式）
        
        Args:
            messages: 消息历史
            tools: 可用工具列表
            temperature: 温度参数（覆盖配置）
            max_tokens: 最大令牌数（覆盖配置）
            
        Returns:
            AI 响应消息
            
        Raises:
            LLMAPIError: API 调用失败
        """
        # 创建临时客户端（如果需要覆盖参数）
        client = self.client
        if temperature is not None or max_tokens is not None:
            client = ChatOpenAI(
                base_url=self.config.api_base,
                api_key=self.config.api_key,
                model=self.config.model_name,
                temperature=temperature if temperature is not None else self.config.temperature,
                max_tokens=max_tokens if max_tokens is not None else self.config.max_tokens,
                timeout=self.config.timeout
            )
        
        # 带重试的调用
        for attempt in range(self.config.max_retries):
            try:
                logger.debug(
                    f"LLM API 调用开始 (尝试 {attempt + 1}/{self.config.max_retries})",
                    extra={
                        "num_messages": len(messages),
                        "has_tools": tools is not None
                    }
                )
                
                if tools:
                    response = await client.bind_tools(tools).ainvoke(messages)
                else:
                    response = await client.ainvoke(messages)
                
                # 记录令牌使用
                self._log_token_usage(response)
                
                logger.info(
                    "LLM API 调用成功",
                    extra={
                        "attempt": attempt + 1,
                        "response_length": len(response.content) if hasattr(response, 'content') else 0
                    }
                )
                
                return response
                
            except Exception as e:
                logger.warning(
                    f"LLM API 调用失败 (尝试 {attempt + 1}/{self.config.max_retries})",
                    extra={
                        "error": str(e),
                        "error_type": type(e).__name__
                    }
                )
                
                if attempt == self.config.max_retries - 1:
                    # 最后一次尝试失败
                    logger.error(
                        "LLM API 调用最终失败",
                        extra={
                            "error": str(e),
                            "total_attempts": self.config.max_retries
                        }
                    )
                    raise LLMAPIError(f"LLM API call failed after {self.config.max_retries} attempts: {str(e)}")
                
                # 指数退避
                wait_time = 2 ** attempt
                logger.debug(f"等待 {wait_time} 秒后重试")
                await asyncio.sleep(wait_time)
    
    async def chat_stream(
        self,
        messages: List[BaseMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        流式聊天
        
        Args:
            messages: 消息历史
            temperature: 温度参数（覆盖配置）
            max_tokens: 最大令牌数（覆盖配置）
            
        Yields:
            响应内容片段
            
        Raises:
            LLMAPIError: API 调用失败
        """
        # 创建流式客户端
        client = ChatOpenAI(
            base_url=self.config.api_base,
            api_key=self.config.api_key,
            model=self.config.model_name,
            temperature=temperature if temperature is not None else self.config.temperature,
            max_tokens=max_tokens if max_tokens is not None else self.config.max_tokens,
            streaming=True,
            timeout=self.config.timeout
        )
        
        try:
            logger.debug(
                "LLM 流式调用开始",
                extra={"num_messages": len(messages)}
            )
            
            chunk_count = 0
            async for chunk in client.astream(messages):
                if hasattr(chunk, 'content') and chunk.content:
                    chunk_count += 1
                    yield chunk.content
            
            logger.info(
                "LLM 流式调用完成",
                extra={"chunk_count": chunk_count}
            )
            
        except Exception as e:
            logger.error(
                "LLM 流式调用失败",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise LLMAPIError(f"LLM streaming failed: {str(e)}")
    
    def _log_token_usage(self, response: AIMessage):
        """
        记录令牌使用
        
        Args:
            response: AI 响应消息
        """
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            usage = TokenUsage(
                prompt_tokens=response.usage_metadata.get('input_tokens', 0),
                completion_tokens=response.usage_metadata.get('output_tokens', 0),
                total_tokens=response.usage_metadata.get('total_tokens', 0)
            )
            
            logger.info(
                "令牌使用统计",
                extra={
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                    "model": self.config.model_name
                }
            )
        else:
            logger.debug("响应中未包含令牌使用信息")
    
    def get_client(self) -> ChatOpenAI:
        """
        获取底层 LangChain 客户端
        
        Returns:
            ChatOpenAI 客户端实例
        """
        return self.client
