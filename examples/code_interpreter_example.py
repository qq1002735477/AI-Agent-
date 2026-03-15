"""
代码解释器使用示例

演示如何使用 CodeInterpreter 执行 Python 代码
"""

import asyncio
from src.code_interpreter import CodeInterpreter


async def main():
    """主函数"""
    # 创建代码解释器实例
    interpreter = CodeInterpreter(timeout=30, memory_limit="512m")
    
    print("=" * 60)
    print("代码解释器示例")
    print("=" * 60)
    
    # 示例 1: 简单的打印
    print("\n示例 1: 简单的打印")
    code1 = "print('Hello from Docker container!')"
    result1 = await interpreter.execute_code(code1)
    print(f"成功: {result1.success}")
    print(f"输出: {result1.stdout}")
    print(f"执行时间: {result1.execution_time:.3f}秒")
    
    # 示例 2: 数学计算
    print("\n示例 2: 数学计算")
    code2 = """
result = sum(range(1, 101))
print(f'1到100的和: {result}')
"""
    result2 = await interpreter.execute_code(code2)
    print(f"成功: {result2.success}")
    print(f"输出: {result2.stdout}")
    
    # 示例 3: 代码错误
    print("\n示例 3: 代码错误")
    code3 = "print(undefined_variable)"
    result3 = await interpreter.execute_code(code3)
    print(f"成功: {result3.success}")
    print(f"错误: {result3.stderr}")
    
    # 示例 4: 危险代码被拒绝
    print("\n示例 4: 危险代码被拒绝")
    code4 = "import os\nos.system('ls')"
    result4 = await interpreter.execute_code(code4)
    print(f"成功: {result4.success}")
    print(f"错误: {result4.stderr}")
    
    # 示例 5: 多行输出
    print("\n示例 5: 多行输出")
    code5 = """
for i in range(5):
    print(f'第 {i+1} 行')
"""
    result5 = await interpreter.execute_code(code5)
    print(f"成功: {result5.success}")
    print(f"输出:\n{result5.stdout}")
    
    # 关闭解释器
    interpreter.close()
    print("\n" + "=" * 60)
    print("示例完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
