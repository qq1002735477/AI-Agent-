# 集成和端到端测试

本目录包含 AI Agent 学习平台的集成测试和端到端测试。

## 测试类型

### 集成测试 (Integration Tests)

集成测试验证多个组件之间的交互：

- **test_conversation_flow.py**: 测试完整的对话流程（用户消息 -> LLM 响应）
- **test_tool_calling_flow.py**: 测试工具调用流程（LLM 请求工具 -> 工具执行 -> LLM 生成响应）
- **test_collaboration_flow.py**: 测试多 Agent 协作流程
- **test_workflow_execution.py**: 测试工作流执行流程
- **test_memory_integration.py**: 测试记忆系统集成

### 端到端测试 (End-to-End Tests)

端到端测试验证整个系统的功能：

- **test_api_endpoints.py**: 测试所有 API 端点的完整性
- **test_websocket_e2e.py**: 测试 WebSocket 连接和消息传递

## 运行测试

### 运行所有集成测试

```bash
pytest tests/integration/ -v
```

### 运行特定测试文件

```bash
pytest tests/integration/test_conversation_flow.py -v
```

### 运行特定测试类

```bash
pytest tests/integration/test_conversation_flow.py::TestConversationFlow -v
```

### 运行特定测试方法

```bash
pytest tests/integration/test_conversation_flow.py::TestConversationFlow::test_simple_conversation_flow -v
```

### 运行端到端测试

```bash
pytest tests/integration/ -m e2e -v
```

### 运行集成测试（排除端到端）

```bash
pytest tests/integration/ -m "not e2e" -v
```

### 跳过慢速测试

```bash
pytest tests/integration/ -m "not slow" -v
```

## 测试覆盖率

生成测试覆盖率报告：

```bash
pytest tests/integration/ --cov=src --cov-report=html
```

查看覆盖率报告：

```bash
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

## 测试配置

测试使用以下配置：

- **数据库**: 内存 SQLite 数据库（每个测试独立）
- **LLM 客户端**: 模拟响应（不调用实际 API）
- **向量数据库**: 禁用（测试不需要）

## 注意事项

### 模拟 LLM 响应

大多数测试使用模拟的 LLM 客户端，不会调用实际的 LLM API。这样可以：

- 加快测试速度
- 避免 API 费用
- 确保测试结果可预测

### 跳过的测试

某些测试被标记为 `@pytest.mark.skip`，原因包括：

- 需要实际的 LLM API 连接
- 需要完整的系统集成
- 需要特定的环境配置

要运行这些测试，需要：

1. 配置 LLM API 密钥
2. 移除 `@pytest.mark.skip` 装饰器
3. 确保所有依赖服务正常运行

### 测试数据清理

每个测试使用独立的数据库会话，测试结束后自动清理。不需要手动清理测试数据。

## 调试测试

### 查看详细输出

```bash
pytest tests/integration/ -v -s
```

### 只运行失败的测试

```bash
pytest tests/integration/ --lf
```

### 进入调试模式

```bash
pytest tests/integration/ --pdb
```

### 查看测试执行时间

```bash
pytest tests/integration/ --durations=10
```

## 持续集成

这些测试应该在 CI/CD 流程中运行：

```yaml
# .github/workflows/test.yml 示例
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov
      - name: Run integration tests
        run: pytest tests/integration/ -v --cov=src
```

## 贡献指南

添加新的集成测试时：

1. 遵循现有的测试结构和命名约定
2. 使用适当的 fixtures
3. 添加清晰的文档字符串
4. 标注验证的需求编号
5. 确保测试是独立的（不依赖其他测试）
6. 使用模拟对象避免外部依赖

## 相关文档

- [需求文档](../../.kiro/specs/ai-agent-learning-platform/requirements.md)
- [设计文档](../../.kiro/specs/ai-agent-learning-platform/design.md)
- [任务列表](../../.kiro/specs/ai-agent-learning-platform/tasks.md)
