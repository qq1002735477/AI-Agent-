"""
工具管理器模块

实现工具定义、注册、管理和执行功能。
"""

import asyncio
from typing import Callable, Dict, Any, List, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool


class ToolDefinition(BaseModel):
    """工具定义数据类"""
    name: str = Field(..., description="工具名称")
    description: str = Field(..., description="工具描述")
    parameters: Dict[str, Any] = Field(..., description="工具参数的 JSON Schema")
    function: Callable = Field(..., description="工具执行函数")
    timeout: int = Field(default=30, description="工具执行超时时间（秒）")

    class Config:
        arbitrary_types_allowed = True


class ToolManager:
    """工具管理器类
    
    负责注册、管理和执行工具，集成 LangChain StructuredTool。
    """

    def __init__(self):
        """初始化工具管理器"""
        self.tools: Dict[str, ToolDefinition] = {}
        self.langchain_tools: Dict[str, BaseTool] = {}

    def register_tool(self, tool_def: ToolDefinition) -> None:
        """注册工具
        
        Args:
            tool_def: 工具定义对象
            
        Raises:
            ValueError: 如果工具名称已存在
        """
        if tool_def.name in self.tools:
            raise ValueError(f"Tool '{tool_def.name}' already registered")
        
        # 转换为 LangChain StructuredTool
        lc_tool = StructuredTool.from_function(
            func=tool_def.function,
            name=tool_def.name,
            description=tool_def.description,
        )
        
        self.tools[tool_def.name] = tool_def
        self.langchain_tools[tool_def.name] = lc_tool

    def get_tools_for_agent(self, tool_ids: List[str]) -> List[BaseTool]:
        """获取 Agent 可用的工具列表
        
        Args:
            tool_ids: 工具ID列表
            
        Returns:
            LangChain BaseTool 对象列表
        """
        return [
            self.langchain_tools[tid]
            for tid in tool_ids
            if tid in self.langchain_tools
        ]

    async def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Any:
        """执行工具
        
        Args:
            tool_name: 工具名称
            parameters: 工具参数
            
        Returns:
            工具执行结果
            
        Raises:
            ValueError: 如果工具不存在
            TimeoutError: 如果工具执行超时
            Exception: 工具执行过程中的其他错误
        """
        if tool_name not in self.tools:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        tool_def = self.tools[tool_name]
        
        # 验证参数（基本验证）
        self._validate_parameters(tool_def, parameters)
        
        # 执行工具函数（带超时控制）
        return await self._execute_with_timeout(
            tool_def.function,
            parameters,
            tool_def.timeout
        )

    def _validate_parameters(
        self,
        tool_def: ToolDefinition,
        parameters: Dict[str, Any]
    ) -> None:
        """验证工具参数
        
        Args:
            tool_def: 工具定义
            parameters: 待验证的参数
            
        Raises:
            ValueError: 如果参数验证失败
        """
        # 检查必需参数
        schema = tool_def.parameters
        if "required" in schema:
            required_params = schema["required"]
            for param in required_params:
                if param not in parameters:
                    raise ValueError(
                        f"Missing required parameter '{param}' for tool '{tool_def.name}'"
                    )

    async def _execute_with_timeout(
        self,
        func: Callable,
        parameters: Dict[str, Any],
        timeout: int
    ) -> Any:
        """带超时的工具执行
        
        Args:
            func: 工具函数
            parameters: 参数字典
            timeout: 超时时间（秒）
            
        Returns:
            工具执行结果
            
        Raises:
            TimeoutError: 如果执行超时
        """
        try:
            # 检查函数是否是异步的
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(
                    func(**parameters),
                    timeout=timeout
                )
            else:
                # 同步函数在线程池中执行
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: func(**parameters)),
                    timeout=timeout
                )
            return result
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Tool execution timeout after {timeout} seconds"
            )

    def list_tools(self) -> List[str]:
        """列出所有已注册的工具名称
        
        Returns:
            工具名称列表
        """
        return list(self.tools.keys())

    def get_tool_definition(self, tool_name: str) -> Optional[ToolDefinition]:
        """获取工具定义
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具定义对象，如果不存在则返回 None
        """
        return self.tools.get(tool_name)

    def unregister_tool(self, tool_name: str) -> None:
        """注销工具
        
        Args:
            tool_name: 工具名称
        """
        if tool_name in self.tools:
            del self.tools[tool_name]
        if tool_name in self.langchain_tools:
            del self.langchain_tools[tool_name]
