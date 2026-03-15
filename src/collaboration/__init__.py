"""
多 Agent 协作系统模块

该模块实现了多 Agent 协作管理功能，包括：
- Agent 注册和角色管理
- Agent 间消息传递
- 任务路由逻辑
- 协作历史记录
- 协作超时控制
"""

from .collaboration_manager import (
    CollaborationManager,
    CollaborationState,
    AgentNode,
)

__all__ = [
    "CollaborationManager",
    "CollaborationState",
    "AgentNode",
]
