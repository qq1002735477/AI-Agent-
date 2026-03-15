"""
内置工具模块

提供示例工具实现，包括搜索、计算器和天气查询工具。
"""

import re
from typing import Dict, Any
from .tool_manager import ToolDefinition, ToolManager


def search_tool(query: str) -> str:
    """搜索工具（示例实现）
    
    Args:
        query: 搜索查询字符串
        
    Returns:
        搜索结果字符串
    """
    # 这是一个示例实现，实际应该调用真实的搜索 API
    return f"搜索结果：关于 '{query}' 的信息。这是一个示例搜索工具的返回结果。"


def calculator_tool(expression: str) -> str:
    """计算器工具（示例实现）
    
    Args:
        expression: 数学表达式字符串
        
    Returns:
        计算结果字符串
        
    Raises:
        ValueError: 如果表达式无效或包含不安全的操作
    """
    # 安全性检查：只允许数字、基本运算符和括号
    if not re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', expression):
        raise ValueError("Invalid expression: only numbers and basic operators (+, -, *, /, parentheses) are allowed")
    
    try:
        # 使用 eval 计算（在生产环境中应该使用更安全的方法）
        result = eval(expression)
        return f"计算结果：{expression} = {result}"
    except Exception as e:
        raise ValueError(f"Failed to evaluate expression: {str(e)}")


def weather_tool(location: str) -> str:
    """天气查询工具（示例实现）
    
    Args:
        location: 地点名称
        
    Returns:
        天气信息字符串
    """
    # 这是一个示例实现，实际应该调用真实的天气 API
    return f"天气信息：{location} 的天气是晴天，温度 22°C。这是一个示例天气工具的返回结果。"


def register_built_in_tools(tool_manager: ToolManager) -> None:
    """注册所有内置工具到工具管理器
    
    Args:
        tool_manager: 工具管理器实例
    """
    # 注册搜索工具
    search_tool_def = ToolDefinition(
        name="search",
        description="搜索工具，用于查询信息",
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索查询字符串"
                }
            },
            "required": ["query"]
        },
        function=search_tool,
        timeout=30
    )
    tool_manager.register_tool(search_tool_def)
    
    # 注册计算器工具
    calculator_tool_def = ToolDefinition(
        name="calculator",
        description="计算器工具，用于执行数学计算",
        parameters={
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "数学表达式，例如：'2 + 2' 或 '(10 * 5) / 2'"
                }
            },
            "required": ["expression"]
        },
        function=calculator_tool,
        timeout=10
    )
    tool_manager.register_tool(calculator_tool_def)
    
    # 注册天气查询工具
    weather_tool_def = ToolDefinition(
        name="weather",
        description="天气查询工具，用于获取指定地点的天气信息",
        parameters={
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "地点名称，例如：'北京' 或 'New York'"
                }
            },
            "required": ["location"]
        },
        function=weather_tool,
        timeout=30
    )
    tool_manager.register_tool(weather_tool_def)
