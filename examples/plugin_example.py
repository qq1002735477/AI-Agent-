"""
插件系统使用示例

演示如何使用插件管理器加载和使用插件。
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.plugins.plugin_manager import PluginManager
from src.tools.tool_manager import ToolManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def main():
    """主函数"""
    print("=" * 60)
    print("插件系统示例")
    print("=" * 60)
    
    # 创建工具管理器
    tool_manager = ToolManager()
    print(f"\n✓ 工具管理器已创建")
    
    # 创建插件管理器
    plugin_dir = project_root / "plugins"
    plugin_manager = PluginManager(str(plugin_dir), tool_manager)
    print(f"✓ 插件管理器已创建，插件目录: {plugin_dir}")
    
    # 加载所有插件
    print("\n" + "-" * 60)
    print("加载插件...")
    print("-" * 60)
    await plugin_manager.load_plugins()
    
    # 列出已加载的插件
    plugins = plugin_manager.list_plugins()
    print(f"\n已加载 {len(plugins)} 个插件:")
    for plugin in plugins:
        print(f"  - {plugin['name']} v{plugin['version']}")
        print(f"    描述: {plugin['description']}")
        print(f"    作者: {plugin['author']}")
        print(f"    状态: {'已启用' if plugin['enabled'] else '未启用'}")
    
    # 启用插件
    print("\n" + "-" * 60)
    print("启用插件...")
    print("-" * 60)
    for plugin in plugins:
        await plugin_manager.enable_plugin(plugin['name'])
        print(f"✓ 已启用插件: {plugin['name']}")
    
    # 列出已注册的工具
    print("\n" + "-" * 60)
    print("已注册的工具:")
    print("-" * 60)
    tools = tool_manager.list_tools()
    for tool_name in tools:
        tool_def = tool_manager.get_tool_definition(tool_name)
        print(f"  - {tool_name}: {tool_def.description}")
    
    # 测试天气插件
    print("\n" + "-" * 60)
    print("测试天气插件...")
    print("-" * 60)
    
    if "get_weather" in tools:
        result = await tool_manager.execute_tool(
            "get_weather",
            {"city": "北京", "unit": "celsius"}
        )
        print(f"查询北京天气:")
        print(f"  温度: {result['temperature']}")
        print(f"  天气: {result['condition']}")
        print(f"  湿度: {result['humidity']}")
    
    if "get_weather_forecast" in tools:
        result = await tool_manager.execute_tool(
            "get_weather_forecast",
            {"city": "上海", "days": 3}
        )
        print(f"\n上海未来 {result['forecast_days']} 天天气预报:")
        for day in result['forecast']:
            print(f"  第 {day['day']} 天: {day['condition']}, "
                  f"最高 {day['temp_high']}°C, 最低 {day['temp_low']}°C")
    
    # 测试数据分析插件
    print("\n" + "-" * 60)
    print("测试数据分析插件...")
    print("-" * 60)
    
    test_data = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    
    if "calculate_statistics" in tools:
        result = await tool_manager.execute_tool(
            "calculate_statistics",
            {"data": test_data}
        )
        print(f"数据统计分析:")
        print(f"  数据: {test_data}")
        print(f"  平均值: {result['mean']}")
        print(f"  中位数: {result['median']}")
        print(f"  最小值: {result['min']}")
        print(f"  最大值: {result['max']}")
        print(f"  标准差: {result['std_dev']}")
    
    if "filter_data" in tools:
        result = await tool_manager.execute_tool(
            "filter_data",
            {"data": test_data, "condition": "greater_than", "threshold": 50}
        )
        print(f"\n数据过滤 (大于 50):")
        print(f"  原始数据量: {result['original_count']}")
        print(f"  过滤后数据量: {result['filtered_count']}")
        print(f"  过滤结果: {result['filtered_data']}")
    
    if "aggregate_data" in tools:
        result = await tool_manager.execute_tool(
            "aggregate_data",
            {"data": test_data, "operation": "sum"}
        )
        print(f"\n数据聚合 (求和):")
        print(f"  结果: {result['result']}")
    
    # 测试插件热重载
    print("\n" + "-" * 60)
    print("测试插件热重载...")
    print("-" * 60)
    
    if "weather_plugin" in [p['name'] for p in plugins]:
        print("重载天气插件...")
        await plugin_manager.reload_plugin("weather_plugin")
        print("✓ 天气插件已重载")
    
    # 禁用插件
    print("\n" + "-" * 60)
    print("禁用插件...")
    print("-" * 60)
    for plugin in plugins:
        await plugin_manager.disable_plugin(plugin['name'])
        print(f"✓ 已禁用插件: {plugin['name']}")
    
    print("\n" + "=" * 60)
    print("示例完成!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
