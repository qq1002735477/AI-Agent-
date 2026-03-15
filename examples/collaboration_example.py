"""
多 Agent 协作系统示例

演示如何使用 CollaborationManager 实现多 Agent 协作。
"""

import asyncio
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.collaboration.collaboration_manager import CollaborationManager
from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.llm.llm_client import LLMClient, LLMConfig
from src.memory.memory_system import MemorySystem
from src.tools.tool_manager import ToolManager
from src.database.connection import get_db_session
from langchain_core.messages import HumanMessage
import time


async def main():
    """主函数"""
    print("=" * 60)
    print("多 Agent 协作系统示例")
    print("=" * 60)
    
    # 1. 初始化组件
    print("\n1. 初始化系统组件...")
    
    # LLM 客户端
    llm_config = LLMConfig(
        api_base="https://api.openai.com/v1",
        api_key="your-api-key-here",
        model_name="gpt-3.5-turbo",
        temperature=0.7,
        max_tokens=2000
    )
    llm_client = LLMClient(llm_config)
    
    # 工具管理器
    tool_manager = ToolManager()
    
    # 记忆系统
    memory_system = MemorySystem(
        vector_store=None,  # 在实际使用中需要初始化 Chroma
        db_session=None
    )
    
    # 对话引擎
    conversation_engine = ConversationEngine(
        llm_client=llm_client,
        memory_system=memory_system,
        tool_manager=tool_manager
    )
    
    # 协作管理器
    collaboration_manager = CollaborationManager(conversation_engine)
    
    print("✓ 系统组件初始化完成")
    
    # 2. 创建和注册 Agent
    print("\n2. 创建和注册 Agent...")
    
    with get_db_session() as db:
        config_manager = AgentConfigManager(db)
        
        # 创建研究员 Agent
        researcher_config = AgentConfig(
            id="researcher",
            name="研究员",
            description="负责研究和收集信息",
            system_prompt="你是一个专业的研究员，擅长收集和分析信息。",
            temperature=0.7,
            max_tokens=2000,
            model_name="gpt-3.5-turbo",
            created_at=time.time(),
            updated_at=time.time()
        )
        config_manager.create_agent(researcher_config)
        
        # 创建作家 Agent
        writer_config = AgentConfig(
            id="writer",
            name="作家",
            description="负责撰写和编辑内容",
            system_prompt="你是一个专业的作家，擅长撰写清晰、引人入胜的内容。",
            temperature=0.8,
            max_tokens=2000,
            model_name="gpt-3.5-turbo",
            created_at=time.time(),
            updated_at=time.time()
        )
        config_manager.create_agent(writer_config)
        
        # 创建审核员 Agent
        reviewer_config = AgentConfig(
            id="reviewer",
            name="审核员",
            description="负责审核和改进内容",
            system_prompt="你是一个专业的审核员，擅长发现问题并提出改进建议。",
            temperature=0.6,
            max_tokens=2000,
            model_name="gpt-3.5-turbo",
            created_at=time.time(),
            updated_at=time.time()
        )
        config_manager.create_agent(reviewer_config)
    
    # 注册 Agent 到协作管理器
    collaboration_manager.register_agent(
        agent_id="researcher",
        role="研究员",
        description="负责研究和收集信息"
    )
    
    collaboration_manager.register_agent(
        agent_id="writer",
        role="作家",
        description="负责撰写和编辑内容"
    )
    
    collaboration_manager.register_agent(
        agent_id="reviewer",
        role="审核员",
        description="负责审核和改进内容"
    )
    
    print("✓ 已注册 3 个 Agent")
    
    # 3. 列出所有 Agent
    print("\n3. 已注册的 Agent:")
    agents = collaboration_manager.list_agents()
    for agent in agents:
        print(f"   - {agent['agent_id']}: {agent['role']} - {agent['description']}")
    
    # 4. Agent 间消息传递示例
    print("\n4. Agent 间消息传递示例...")
    
    # 研究员向作家发送消息
    await collaboration_manager.send_message(
        from_agent="researcher",
        to_agent="writer",
        message=HumanMessage(content="我已经完成了关于 AI 的研究，这里是关键信息...")
    )
    
    # 检查作家的消息队列
    writer_messages = collaboration_manager.get_messages("writer")
    print(f"✓ 作家收到 {len(writer_messages)} 条消息")
    
    # 5. 执行协作任务
    print("\n5. 执行协作任务...")
    print("   任务: 撰写一篇关于 AI 的文章")
    print("   注意: 这需要有效的 OpenAI API 密钥才能实际执行")
    
    # 在实际使用中，取消下面的注释来执行协作任务
    # try:
    #     result = await collaboration_manager.execute_collaboration(
    #         task="请撰写一篇关于人工智能的简短文章",
    #         initial_agent="researcher",
    #         timeout=300
    #     )
    #     
    #     print(f"\n✓ 协作任务完成")
    #     print(f"   协作 ID: {result['collaboration_id']}")
    #     print(f"   执行时间: {result['elapsed_time']:.2f} 秒")
    #     print(f"   结果: {result['result']}")
    # except Exception as e:
    #     print(f"✗ 协作任务失败: {e}")
    
    # 6. 查看协作历史
    print("\n6. 协作历史记录:")
    history = collaboration_manager.get_collaboration_history(limit=5)
    for i, record in enumerate(history, 1):
        print(f"   {i}. 类型: {record['type']}")
        if record['type'] == 'message':
            print(f"      从: {record['from_agent']} -> 到: {record['to_agent']}")
    
    # 7. 清理
    print("\n7. 清理资源...")
    collaboration_manager.clear_messages("writer")
    collaboration_manager.clear_collaboration_history()
    print("✓ 清理完成")
    
    print("\n" + "=" * 60)
    print("示例完成！")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
