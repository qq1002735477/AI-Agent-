# AI Agent Learning Platform - 开发者指南

本文档为开发者提供平台架构、扩展指南和最佳实践。

## 目录

- [架构概述](#架构概述)
- [核心组件](#核心组件)
- [开发环境设置](#开发环境设置)
- [代码规范](#代码规范)
- [扩展指南](#扩展指南)
- [测试指南](#测试指南)
- [调试技巧](#调试技巧)
- [贡献指南](#贡献指南)

## 架构概述

### 系统架构

AI Agent 学习平台采用分层架构设计：

```
┌─────────────────────────────────────────┐
│          前端层 (React + TypeScript)      │
├─────────────────────────────────────────┤
│          API 层 (FastAPI)                │
├─────────────────────────────────────────┤
│          核心层 (Business Logic)         │
│  ┌──────────┬──────────┬──────────┐    │
│  │ 对话引擎  │ 工作流   │ 协作管理  │    │
│  ├──────────┼──────────┼──────────┤    │
│  │ 记忆系统  │ 规划器   │ 反思引擎  │    │
│  └──────────┴──────────┴──────────┘    │
├─────────────────────────────────────────┤
│          工具层 (Tools & Plugins)        │
│  ┌──────────┬──────────┬──────────┐    │
│  │ 工具管理  │ 代码解释  │ 插件系统  │    │
│  └──────────┴──────────┴──────────┘    │
├─────────────────────────────────────────┤
│          数据层 (Database & Vector DB)   │
│  ┌──────────┬──────────────────────┐   │
│  │ SQLAlchemy│    Chroma Vector DB  │   │
│  └──────────┴──────────────────────┘   │
└─────────────────────────────────────────┘
```

### 技术栈

- **后端框架**: FastAPI (异步 Web 框架)
- **AI 框架**: LangChain + LangGraph
- **数据库**: SQLAlchemy (ORM)
- **向量数据库**: Chroma
- **前端**: React + TypeScript
- **代码执行**: Docker
- **测试**: pytest + Hypothesis

### 设计原则

1. **模块化**: 每个功能模块独立，低耦合高内聚
2. **可扩展**: 通过插件系统支持功能扩展
3. **类型安全**: 使用 Pydantic 进行数据验证
4. **异步优先**: 使用异步 I/O 提升性能
5. **可观测性**: 完善的日志和监控机制

## 核心组件

### 1. 对话引擎 (ConversationEngine)

**位置**: `src/conversation/conversation_engine.py`

**职责**:
- 处理用户消息
- 管理会话上下文
- 调用 LLM 生成响应
- 协调工具调用

**关键方法**:

```python
async def process_message(
    session_id: str,
    user_message: str,
    agent_config: AgentConfig
) -> str:
    """处理用户消息并返回响应"""
    pass

async def call_llm_with_tools(
    messages: List[BaseMessage],
    tools: List[Any],
    agent_config: AgentConfig
) -> AIMessage:
    """调用 LLM 并支持工具调用"""
    pass
```

### 2. Agent 配置管理 (AgentConfigManager)

**位置**: `src/agent/agent_config.py`

**职责**:
- 创建和管理 Agent 配置
- 验证配置参数
- 版本控制

**数据模型**:

```python
class AgentConfig(BaseModel):
    id: str
    name: str
    description: str
    system_prompt: str
    temperature: float = 0.7
    max_tokens: int = 2000
    model_name: str = "gpt-3.5-turbo"
    tool_ids: List[str] = []
    memory_type: str = "buffer"
    enable_planning: bool = False
    enable_reflection: bool = False
```

### 3. 工具管理器 (ToolManager)

**位置**: `src/tools/tool_manager.py`

**职责**:
- 注册和管理工具
- 执行工具调用
- 超时控制

**使用示例**:

```python
# 注册工具
tool_manager.register_tool(ToolDefinition(
    name="calculator",
    description="Perform mathematical calculations",
    parameters={...},
    function=calculator_func
))

# 执行工具
result = await tool_manager.execute_tool(
    "calculator",
    {"expression": "2 + 2"}
)
```

### 4. 记忆系统 (MemorySystem)

**位置**: `src/memory/memory_system.py`

**职责**:
- 管理短期、长期和情景记忆
- 向量检索
- 记忆清理

**记忆类型**:

- **短期记忆**: 最近 10 轮对话
- **长期记忆**: 重要信息的持久化存储
- **情景记忆**: 用户偏好和习惯

### 5. 规划器 (Planner)

**位置**: `src/planning/planner.py`

**职责**:
- 任务分解
- 生成执行计划
- 依赖关系管理

### 6. 反思引擎 (ReflectionEngine)

**位置**: `src/reflection/reflection_engine.py`

**职责**:
- 分析执行结果
- 生成改进建议
- 存储反思记录

### 7. 代码解释器 (CodeInterpreter)

**位置**: `src/code_interpreter/code_interpreter.py`

**职责**:
- 安全执行 Python 代码
- 资源限制
- 结果捕获

### 8. 插件管理器 (PluginManager)

**位置**: `src/plugins/plugin_manager.py`

**职责**:
- 动态加载插件
- 生命周期管理
- 依赖验证

## 开发环境设置

### 1. 克隆仓库

```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

### 2. 创建虚拟环境

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. 安装开发依赖

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # 如果有开发依赖文件
```

或安装开发工具：

```bash
pip install pytest pytest-asyncio pytest-cov pytest-mock hypothesis
pip install black flake8 mypy pylint
pip install ipython ipdb
```

### 4. 配置 IDE

#### VS Code

推荐安装扩展：
- Python
- Pylance
- Python Test Explorer
- Docker

配置 `.vscode/settings.json`:

```json
{
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "python.testing.pytestEnabled": true,
    "python.testing.unittestEnabled": false,
    "editor.formatOnSave": true
}
```

#### PyCharm

1. 设置 Python 解释器为虚拟环境
2. 启用 pytest 作为测试运行器
3. 配置代码格式化工具为 Black

### 5. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件设置开发环境变量。

### 6. 初始化数据库

```bash
python -c "from src.database.connection import init_db; init_db()"
```

### 7. 运行测试

```bash
pytest
```

## 代码规范

### Python 代码风格

遵循 PEP 8 规范，使用 Black 进行代码格式化。

#### 格式化代码

```bash
# 格式化所有代码
black src/ tests/

# 检查格式
black --check src/ tests/
```

#### Linting

```bash
# 使用 flake8
flake8 src/ tests/

# 使用 pylint
pylint src/
```

#### 类型检查

```bash
mypy src/
```

### 命名约定

- **类名**: PascalCase (例如: `ConversationEngine`)
- **函数名**: snake_case (例如: `process_message`)
- **常量**: UPPER_SNAKE_CASE (例如: `MAX_TOKENS`)
- **私有方法**: 前缀下划线 (例如: `_internal_method`)

### 文档字符串

使用 Google 风格的文档字符串：

```python
def process_message(session_id: str, message: str) -> str:
    """处理用户消息并返回响应。
    
    Args:
        session_id: 会话唯一标识符
        message: 用户输入的消息
        
    Returns:
        Agent 生成的响应文本
        
    Raises:
        ValidationError: 当消息为空时
        LLMAPIError: 当 LLM API 调用失败时
    """
    pass
```

### 类型注解

所有公共函数和方法必须包含类型注解：

```python
from typing import List, Optional, Dict, Any

async def get_memories(
    session_id: str,
    memory_type: Optional[str] = None
) -> List[Memory]:
    """获取会话记忆"""
    pass
```

## 扩展指南

### 创建自定义工具

#### 1. 定义工具函数

```python
# src/tools/custom_tools.py

def weather_tool(location: str) -> str:
    """查询天气信息
    
    Args:
        location: 城市名称
        
    Returns:
        天气信息描述
    """
    # 实现天气查询逻辑
    return f"{location} 的天气是晴天"
```

#### 2. 注册工具

```python
from src.tools.tool_manager import ToolManager, ToolDefinition

tool_manager = ToolManager()

tool_manager.register_tool(ToolDefinition(
    name="weather",
    description="查询指定城市的天气信息",
    parameters={
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "城市名称"
            }
        },
        "required": ["location"]
    },
    function=weather_tool
))
```

### 创建插件

#### 1. 创建插件文件

```python
# plugins/my_plugin.py

from src.plugins.plugin_manager import Plugin, PluginMetadata
from src.tools.tool_manager import ToolManager, ToolDefinition

class MyPlugin(Plugin):
    """自定义插件示例"""
    
    def __init__(self):
        metadata = PluginMetadata(
            name="my-plugin",
            version="1.0.0",
            description="我的自定义插件",
            author="Your Name",
            dependencies=["requests"],
            entry_point="MyPlugin"
        )
        super().__init__(metadata)
    
    async def on_init(self):
        """初始化钩子"""
        print(f"Plugin {self.metadata.name} initialized")
    
    async def on_start(self):
        """启动钩子"""
        print(f"Plugin {self.metadata.name} started")
    
    def register_tools(self, tool_manager: ToolManager):
        """注册工具"""
        tool_manager.register_tool(ToolDefinition(
            name="my_tool",
            description="我的自定义工具",
            parameters={...},
            function=self.my_tool_function
        ))
    
    def my_tool_function(self, param: str) -> str:
        """工具函数实现"""
        return f"Processed: {param}"
    
    def extend_prompts(self) -> Dict[str, str]:
        """扩展提示词模板"""
        return {
            "my_template": "这是一个自定义模板: {{variable}}"
        }
```

#### 2. 放置插件文件

将插件文件放在 `plugins/` 目录下，系统启动时会自动加载。

### 创建自定义 Agent

```python
from src.agent.agent_config import AgentConfig, AgentConfigManager

# 创建专门的数据分析 Agent
data_analyst_config = AgentConfig(
    id="data-analyst",
    name="数据分析师",
    description="专门进行数据分析和可视化的 Agent",
    system_prompt="""你是一个专业的数据分析师。
    你擅长使用 Python 进行数据分析和可视化。
    当用户提供数据时，你会进行深入分析并生成可视化图表。""",
    temperature=0.3,
    max_tokens=3000,
    tool_ids=["code_interpreter", "data_analysis"],
    enable_planning=True,
    enable_reflection=True
)

# 保存配置
agent_manager = AgentConfigManager(db_session)
await agent_manager.create_agent(data_analyst_config)
```

### 扩展工作流节点

```python
from src.workflow.workflow_engine import WorkflowEngine, WorkflowNode

# 创建自定义节点类型
class CustomNode:
    async def __call__(self, state: WorkflowState) -> WorkflowState:
        # 实现自定义逻辑
        result = self.process(state["input"])
        state["node_outputs"][self.node_id] = result
        return state
    
    def process(self, input_data: str) -> str:
        # 自定义处理逻辑
        return f"Processed: {input_data}"
```

## 测试指南

### 测试结构

```
tests/
├── unit/                  # 单元测试
│   ├── test_conversation_engine.py
│   ├── test_agent_config.py
│   └── ...
├── property/              # 属性测试
│   ├── test_conversation_properties.py
│   └── ...
├── integration/           # 集成测试
│   ├── test_agent_workflow.py
│   └── ...
└── conftest.py           # 共享夹具
```

### 编写单元测试

```python
import pytest
from src.conversation.conversation_engine import ConversationEngine

class TestConversationEngine:
    @pytest.fixture
    def engine(self):
        """测试夹具"""
        return ConversationEngine(
            llm_client=MockLLMClient(),
            memory_system=MockMemorySystem(),
            tool_manager=MockToolManager()
        )
    
    def test_create_session(self, engine):
        """测试创建会话"""
        session_id = engine.create_session("agent-1")
        assert session_id is not None
        assert isinstance(session_id, str)
    
    @pytest.mark.asyncio
    async def test_process_message(self, engine):
        """测试处理消息"""
        session_id = engine.create_session("agent-1")
        response = await engine.process_message(
            session_id,
            "Hello",
            agent_config
        )
        assert response is not None
```

### 编写属性测试

```python
from hypothesis import given, strategies as st

class TestConversationProperties:
    @given(messages=st.lists(st.text(min_size=1), min_size=1))
    def test_message_roundtrip(self, messages):
        """
        Feature: ai-agent-learning-platform, Property 1: 会话消息往返一致性
        """
        engine = ConversationEngine(...)
        session_id = engine.create_session("agent-1")
        
        for msg in messages:
            engine.add_message(session_id, "user", msg)
        
        history = engine.get_session_messages(session_id)
        retrieved = [m.content for m in history if m.role == "user"]
        
        assert retrieved == messages
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/unit/test_conversation_engine.py

# 运行特定测试
pytest tests/unit/test_conversation_engine.py::TestConversationEngine::test_create_session

# 生成覆盖率报告
pytest --cov=src --cov-report=html

# 运行属性测试（更多迭代）
pytest tests/property/ --hypothesis-profile=ci
```

### Mock 和 Fixture

```python
# conftest.py

import pytest
from unittest.mock import Mock

@pytest.fixture
def mock_llm_client():
    """Mock LLM 客户端"""
    client = Mock()
    client.chat.return_value = AIMessage(content="Mocked response")
    return client

@pytest.fixture
def db_session():
    """测试数据库会话"""
    # 创建测试数据库
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    session.close()
```

## 调试技巧

### 使用 IPython 调试

```python
# 在代码中插入断点
import ipdb; ipdb.set_trace()

# 或使用 breakpoint()
breakpoint()
```

### 日志调试

```python
from src.utils.logger import get_logger

logger = get_logger(__name__)

logger.debug("调试信息")
logger.info("普通信息")
logger.warning("警告信息")
logger.error("错误信息", exc_info=True)
```

### 查看 SQL 查询

```python
# 启用 SQLAlchemy 日志
import logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

### 性能分析

```python
import cProfile
import pstats

# 分析函数性能
profiler = cProfile.Profile()
profiler.enable()

# 执行代码
result = await some_function()

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(10)
```

### Docker 调试

```bash
# 进入容器
docker-compose exec backend bash

# 查看容器日志
docker-compose logs -f backend

# 检查容器资源使用
docker stats
```

## 贡献指南

### 提交代码流程

1. **Fork 仓库**

2. **创建功能分支**

```bash
git checkout -b feature/my-new-feature
```

3. **编写代码和测试**

4. **运行测试和代码检查**

```bash
# 运行测试
pytest

# 代码格式化
black src/ tests/

# 代码检查
flake8 src/ tests/
mypy src/
```

5. **提交更改**

```bash
git add .
git commit -m "feat: add new feature"
```

提交信息格式：
- `feat:` 新功能
- `fix:` 修复 bug
- `docs:` 文档更新
- `style:` 代码格式调整
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

6. **推送到 Fork 仓库**

```bash
git push origin feature/my-new-feature
```

7. **创建 Pull Request**

### 代码审查清单

- [ ] 代码遵循项目规范
- [ ] 包含必要的测试
- [ ] 所有测试通过
- [ ] 文档已更新
- [ ] 无明显的性能问题
- [ ] 无安全隐患

### 报告 Bug

提交 Issue 时请包含：

1. **环境信息**
   - Python 版本
   - 操作系统
   - 依赖版本

2. **问题描述**
   - 预期行为
   - 实际行为
   - 错误信息

3. **复现步骤**
   - 详细的操作步骤
   - 最小化的复现代码

4. **日志输出**
   - 相关的日志信息
   - 堆栈跟踪

## 最佳实践

### 1. 异步编程

优先使用异步函数：

```python
# 好的做法
async def process_data(data: str) -> str:
    result = await async_operation(data)
    return result

# 避免阻塞操作
async def bad_example():
    time.sleep(1)  # 不要这样做！
    
async def good_example():
    await asyncio.sleep(1)  # 使用异步版本
```

### 2. 错误处理

使用自定义异常类：

```python
from src.utils.errors import ValidationError, LLMAPIError

try:
    result = await process_message(message)
except ValidationError as e:
    logger.warning(f"Validation failed: {e}")
    raise
except LLMAPIError as e:
    logger.error(f"LLM API error: {e}")
    # 返回友好的错误信息
    return "抱歉，服务暂时不可用"
```

### 3. 配置管理

使用配置类而不是硬编码：

```python
# 好的做法
from src.config.config_manager import get_config

config = get_config()
timeout = config.get("tools.execution_timeout", 30)

# 避免硬编码
timeout = 30  # 不要这样做
```

### 4. 数据库操作

使用上下文管理器：

```python
from src.database.connection import get_db_session

async with get_db_session() as session:
    agent = await session.get(AgentModel, agent_id)
    # 操作完成后自动提交或回滚
```

### 5. 日志记录

记录有意义的信息：

```python
# 好的做法
logger.info(
    "Processing message",
    extra={
        "session_id": session_id,
        "message_length": len(message),
        "agent_id": agent_id
    }
)

# 避免无用的日志
logger.info("Processing...")  # 信息不足
```

## 常见问题

### Q: 如何添加新的 LLM 提供商？

A: 实现 `LLMClient` 接口：

```python
class CustomLLMClient(LLMClient):
    async def chat(self, messages: List[BaseMessage]) -> AIMessage:
        # 实现自定义 LLM 调用逻辑
        pass
```

### Q: 如何自定义记忆检索策略？

A: 继承 `MemorySystem` 并重写 `retrieve_relevant_memories` 方法。

### Q: 如何优化大规模部署？

A: 参考 [DEPLOYMENT.md](DEPLOYMENT.md) 中的性能优化章节。

## 资源链接

- [LangChain 文档](https://python.langchain.com/)
- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Pydantic 文档](https://docs.pydantic.dev/)
- [Hypothesis 文档](https://hypothesis.readthedocs.io/)

## 联系方式

- GitHub Issues: [项目 Issues 页面]
- 邮件: [维护者邮箱]
- 讨论区: [GitHub Discussions]
