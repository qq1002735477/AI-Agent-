"""
内置工具单元测试
"""

import pytest
from src.tools.built_in_tools import (
    search_tool,
    calculator_tool,
    weather_tool,
    register_built_in_tools
)
from src.tools.tool_manager import ToolManager


class TestSearchTool:
    """测试搜索工具"""
    
    def test_search_tool_returns_result(self):
        """测试搜索工具返回结果"""
        result = search_tool("Python programming")
        
        assert isinstance(result, str)
        assert "Python programming" in result
        assert "搜索结果" in result
    
    def test_search_tool_with_empty_query(self):
        """测试空查询字符串"""
        result = search_tool("")
        
        assert isinstance(result, str)
        assert "搜索结果" in result
    
    def test_search_tool_with_special_characters(self):
        """测试包含特殊字符的查询"""
        result = search_tool("C++ & Python")
        
        assert isinstance(result, str)
        assert "C++ & Python" in result


class TestCalculatorTool:
    """测试计算器工具"""
    
    def test_calculator_addition(self):
        """测试加法运算"""
        result = calculator_tool("2 + 3")
        
        assert "5" in result
        assert "2 + 3" in result
    
    def test_calculator_subtraction(self):
        """测试减法运算"""
        result = calculator_tool("10 - 4")
        
        assert "6" in result
    
    def test_calculator_multiplication(self):
        """测试乘法运算"""
        result = calculator_tool("5 * 6")
        
        assert "30" in result
    
    def test_calculator_division(self):
        """测试除法运算"""
        result = calculator_tool("20 / 4")
        
        assert "5" in result
    
    def test_calculator_complex_expression(self):
        """测试复杂表达式"""
        result = calculator_tool("(10 + 5) * 2")
        
        assert "30" in result
    
    def test_calculator_decimal_numbers(self):
        """测试小数运算"""
        result = calculator_tool("3.5 + 2.5")
        
        assert "6" in result
    
    def test_calculator_invalid_expression_with_letters(self):
        """测试包含字母的无效表达式"""
        with pytest.raises(ValueError, match="Invalid expression"):
            calculator_tool("2 + abc")
    
    def test_calculator_invalid_expression_with_dangerous_code(self):
        """测试包含危险代码的表达式"""
        with pytest.raises(ValueError, match="Invalid expression"):
            calculator_tool("__import__('os').system('ls')")
    
    def test_calculator_division_by_zero(self):
        """测试除以零的错误处理"""
        with pytest.raises(ValueError, match="Failed to evaluate"):
            calculator_tool("10 / 0")
    
    def test_calculator_empty_expression(self):
        """测试空表达式"""
        with pytest.raises(ValueError):
            calculator_tool("")


class TestWeatherTool:
    """测试天气查询工具"""
    
    def test_weather_tool_returns_result(self):
        """测试天气工具返回结果"""
        result = weather_tool("北京")
        
        assert isinstance(result, str)
        assert "北京" in result
        assert "天气信息" in result
    
    def test_weather_tool_with_english_location(self):
        """测试英文地点名称"""
        result = weather_tool("New York")
        
        assert isinstance(result, str)
        assert "New York" in result
    
    def test_weather_tool_with_empty_location(self):
        """测试空地点名称"""
        result = weather_tool("")
        
        assert isinstance(result, str)
        assert "天气信息" in result


class TestRegisterBuiltInTools:
    """测试注册内置工具"""
    
    @pytest.fixture
    def tool_manager(self):
        """创建工具管理器实例"""
        return ToolManager()
    
    def test_register_all_built_in_tools(self, tool_manager):
        """测试注册所有内置工具"""
        register_built_in_tools(tool_manager)
        
        tools = tool_manager.list_tools()
        
        assert "search" in tools
        assert "calculator" in tools
        assert "weather" in tools
        assert len(tools) == 3
    
    def test_registered_tools_have_correct_properties(self, tool_manager):
        """测试注册的工具具有正确的属性"""
        register_built_in_tools(tool_manager)
        
        # 检查搜索工具
        search_def = tool_manager.get_tool_definition("search")
        assert search_def is not None
        assert search_def.name == "search"
        assert "query" in search_def.parameters["properties"]
        assert "query" in search_def.parameters["required"]
        
        # 检查计算器工具
        calc_def = tool_manager.get_tool_definition("calculator")
        assert calc_def is not None
        assert calc_def.name == "calculator"
        assert "expression" in calc_def.parameters["properties"]
        
        # 检查天气工具
        weather_def = tool_manager.get_tool_definition("weather")
        assert weather_def is not None
        assert weather_def.name == "weather"
        assert "location" in weather_def.parameters["properties"]
    
    @pytest.mark.asyncio
    async def test_registered_tools_are_executable(self, tool_manager):
        """测试注册的工具可以执行"""
        register_built_in_tools(tool_manager)
        
        # 执行搜索工具
        search_result = await tool_manager.execute_tool(
            "search",
            {"query": "test"}
        )
        assert isinstance(search_result, str)
        
        # 执行计算器工具
        calc_result = await tool_manager.execute_tool(
            "calculator",
            {"expression": "1 + 1"}
        )
        assert isinstance(calc_result, str)
        assert "2" in calc_result
        
        # 执行天气工具
        weather_result = await tool_manager.execute_tool(
            "weather",
            {"location": "Beijing"}
        )
        assert isinstance(weather_result, str)
    
    def test_registered_tools_have_timeout(self, tool_manager):
        """测试注册的工具具有超时设置"""
        register_built_in_tools(tool_manager)
        
        search_def = tool_manager.get_tool_definition("search")
        assert search_def.timeout == 30
        
        calc_def = tool_manager.get_tool_definition("calculator")
        assert calc_def.timeout == 10
        
        weather_def = tool_manager.get_tool_definition("weather")
        assert weather_def.timeout == 30
