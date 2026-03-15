# AI Agent Learning Platform - API 文档

本文档描述 AI Agent 学习平台的 RESTful API 和 WebSocket 接口。

## 基础信息

- **Base URL**: `http://localhost:8000`
- **API 版本**: v1
- **内容类型**: `application/json`

## 认证

当前版本暂未实现认证。生产环境建议添加 JWT 或 OAuth2 认证。

## 通用响应格式

### 成功响应

```json
{
    "data": {...},
    "message": "Success"
}
```

### 错误响应

```json
{
    "error": {
        "code": "ERROR_CODE",
        "message": "Error description",
        "details": {...}
    }
}
```

## API 端点

### Agent 管理

#### 创建 Agent

```http
POST /api/agents
```

**请求体**:

```json
{
    "name": "助手",
    "description": "通用助手 Agent",
    "system_prompt": "你是一个有帮助的 AI 助手",
    "temperature": 0.7,
    "max_tokens": 2000,
    "model_name": "gpt-3.5-turbo",
    "tool_ids": ["calculator", "search"],
    "memory_type": "buffer",
    "memory_capacity": 1000,
    "enable_planning": false,
    "enable_reflection": false
}
```

**响应**:

```json
{
    "id": "agent-123",
    "name": "助手",
    "description": "通用助手 Agent",
    "system_prompt": "你是一个有帮助的 AI 助手",
    "temperature": 0.7,
    "max_tokens": 2000,
    "model_name": "gpt-3.5-turbo",
    "tool_ids": ["calculator", "search"],
    "memory_type": "buffer",
    "memory_capacity": 1000,
    "enable_planning": false,
    "enable_reflection": false,
    "version": 1,
    "created_at": 1234567890.0,
    "updated_at": 1234567890.0
}
```

#### 列出所有 Agent

```http
GET /api/agents
```

**响应**:

```json
[
    {
        "id": "agent-123",
        "name": "助手",
        "description": "通用助手 Agent",
        ...
    },
    ...
]
```

#### 获取 Agent 详情

```http
GET /api/agents/{agent_id}
```

**响应**: 同创建 Agent 响应

#### 更新 Agent

```http
PUT /api/agents/{agent_id}
```

**请求体**: 同创建 Agent，所有字段可选

**响应**: 更新后的 Agent 配置

#### 删除 Agent

```http
DELETE /api/agents/{agent_id}
```

**响应**:

```json
{
    "message": "Agent deleted successfully"
}
```

### 会话管理

#### 创建会话

```http
POST /api/sessions
```

**请求体**:

```json
{
    "agent_id": "agent-123"
}
```

**响应**:

```json
{
    "session_id": "session-456",
    "agent_id": "agent-123",
    "created_at": 1234567890.0
}
```

#### 获取会话消息历史

```http
GET /api/sessions/{session_id}/messages
```

**查询参数**:
- `limit` (可选): 返回消息数量，默认 50
- `offset` (可选): 偏移量，默认 0

**响应**:

```json
{
    "messages": [
        {
            "id": "msg-1",
            "role": "user",
            "content": "你好",
            "timestamp": 1234567890.0
        },
        {
            "id": "msg-2",
            "role": "assistant",
            "content": "你好！有什么我可以帮助你的吗？",
            "timestamp": 1234567891.0
        }
    ],
    "total": 2
}
```

#### 发送消息（非流式）

```http
POST /api/sessions/{session_id}/messages
```

**请求体**:

```json
{
    "message": "什么是人工智能？"
}
```

**响应**:

```json
{
    "message_id": "msg-3",
    "role": "assistant",
    "content": "人工智能（AI）是计算机科学的一个分支...",
    "timestamp": 1234567892.0
}
```

#### 发送消息（流式）

```http
POST /api/sessions/{session_id}/messages/stream
```

**请求体**: 同非流式

**响应**: Server-Sent Events (SSE) 流

```
data: {"chunk": "人工"}
data: {"chunk": "智能"}
data: {"chunk": "（AI）"}
...
data: {"done": true}
```

#### 删除会话

```http
DELETE /api/sessions/{session_id}
```

**响应**:

```json
{
    "message": "Session deleted successfully"
}
```

### WebSocket 接口

#### 聊天 WebSocket

```
ws://localhost:8000/ws/chat/{session_id}
```

**连接**: 建立 WebSocket 连接

**发送消息**:

```json
{
    "type": "message",
    "content": "你好"
}
```

**接收消息**:

```json
{
    "type": "chunk",
    "content": "你好"
}
```

或

```json
{
    "type": "done",
    "message_id": "msg-123"
}
```

**错误消息**:

```json
{
    "type": "error",
    "error": "Error description"
}
```

### 记忆系统

#### 获取会话记忆

```http
GET /api/sessions/{session_id}/memories
```

**查询参数**:
- `memory_type` (可选): 记忆类型 (short_term, long_term, episodic)

**响应**:

```json
{
    "memories": [
        {
            "id": "mem-1",
            "content": "用户喜欢 Python 编程",
            "memory_type": "episodic",
            "importance": 0.8,
            "timestamp": 1234567890.0
        }
    ]
}
```

#### 添加记忆

```http
POST /api/sessions/{session_id}/memories
```

**请求体**:

```json
{
    "content": "用户喜欢 Python 编程",
    "memory_type": "episodic",
    "importance": 0.8
}
```

**响应**: 创建的记忆对象

### 工作流管理

#### 创建工作流

```http
POST /api/workflows
```

**请求体**:

```json
{
    "name": "数据分析工作流",
    "description": "自动化数据分析流程",
    "nodes": [
        {
            "id": "node-1",
            "type": "agent",
            "config": {
                "agent_id": "data-analyst"
            },
            "next_nodes": ["node-2"]
        },
        {
            "id": "node-2",
            "type": "tool",
            "config": {
                "tool_name": "code_interpreter",
                "parameters": {}
            },
            "next_nodes": []
        }
    ],
    "start_node": "node-1"
}
```

**响应**: 创建的工作流对象

#### 列出工作流

```http
GET /api/workflows
```

**响应**: 工作流列表

#### 执行工作流

```http
POST /api/workflows/{workflow_id}/execute
```

**请求体**:

```json
{
    "input_data": "分析这些数据: [1, 2, 3, 4, 5]"
}
```

**响应**:

```json
{
    "execution_id": "exec-123",
    "status": "completed",
    "result": {
        "node_outputs": {
            "node-1": "...",
            "node-2": "..."
        },
        "final_output": "分析结果..."
    }
}
```

### 插件管理

#### 列出插件

```http
GET /api/plugins
```

**响应**:

```json
{
    "plugins": [
        {
            "name": "weather-plugin",
            "version": "1.0.0",
            "description": "天气查询插件",
            "enabled": true
        }
    ]
}
```

#### 启用插件

```http
POST /api/plugins/{plugin_name}/enable
```

**响应**:

```json
{
    "message": "Plugin enabled successfully"
}
```

#### 禁用插件

```http
POST /api/plugins/{plugin_name}/disable
```

**响应**:

```json
{
    "message": "Plugin disabled successfully"
}
```

#### 重载插件

```http
POST /api/plugins/{plugin_name}/reload
```

**响应**:

```json
{
    "message": "Plugin reloaded successfully"
}
```

### 提示词模板

#### 创建模板

```http
POST /api/templates
```

**请求体**:

```json
{
    "name": "greeting",
    "description": "问候模板",
    "template": "你好，{{name}}！欢迎使用 {{product}}。",
    "variables": ["name", "product"]
}
```

**响应**: 创建的模板对象

#### 列出模板

```http
GET /api/templates
```

**响应**: 模板列表

#### 渲染模板

```http
POST /api/templates/{template_name}/render
```

**请求体**:

```json
{
    "variables": {
        "name": "张三",
        "product": "AI Agent 平台"
    }
}
```

**响应**:

```json
{
    "rendered": "你好，张三！欢迎使用 AI Agent 平台。"
}
```

### 规划和反思

#### 创建执行计划

```http
POST /api/planning/create
```

**请求体**:

```json
{
    "task": "开发一个 Web 应用"
}
```

**响应**:

```json
{
    "plan_id": "plan-123",
    "task": "开发一个 Web 应用",
    "sub_tasks": [
        {
            "id": "task-1",
            "description": "设计数据库架构",
            "expected_output": "数据库设计文档",
            "dependencies": [],
            "status": "pending"
        },
        {
            "id": "task-2",
            "description": "实现后端 API",
            "expected_output": "API 代码",
            "dependencies": ["task-1"],
            "status": "pending"
        }
    ],
    "execution_order": ["task-1", "task-2"],
    "total_estimated_time": 7200
}
```

#### 执行计划

```http
POST /api/planning/{plan_id}/execute
```

**响应**:

```json
{
    "execution_id": "exec-456",
    "status": "running",
    "progress": {
        "completed": 1,
        "total": 2,
        "current_task": "task-2"
    }
}
```

#### 获取反思记录

```http
GET /api/reflections
```

**查询参数**:
- `task_query` (可选): 任务关键词搜索

**响应**:

```json
{
    "reflections": [
        {
            "id": "ref-1",
            "task": "开发 Web 应用",
            "success_score": 0.85,
            "identified_issues": [
                "数据库设计不够优化"
            ],
            "improvement_suggestions": [
                "添加索引提升查询性能"
            ],
            "timestamp": 1234567890.0
        }
    ]
}
```

### 代码执行

#### 执行代码

```http
POST /api/code/execute
```

**请求体**:

```json
{
    "code": "print('Hello, World!')\nresult = 2 + 2\nprint(result)"
}
```

**响应**:

```json
{
    "success": true,
    "stdout": "Hello, World!\n4\n",
    "stderr": "",
    "execution_time": 0.123,
    "images": []
}
```

**错误响应**:

```json
{
    "success": false,
    "stdout": "",
    "stderr": "NameError: name 'undefined_var' is not defined",
    "execution_time": 0.05
}
```

## 错误代码

| 错误代码 | HTTP 状态码 | 说明 |
|---------|-----------|------|
| `VALIDATION_ERROR` | 400 | 请求参数验证失败 |
| `RESOURCE_NOT_FOUND` | 404 | 资源不存在 |
| `TIMEOUT_ERROR` | 408 | 操作超时 |
| `LLM_API_ERROR` | 502 | LLM API 调用失败 |
| `TOOL_EXECUTION_ERROR` | 500 | 工具执行失败 |
| `CODE_EXECUTION_ERROR` | 500 | 代码执行失败 |
| `PLUGIN_LOAD_ERROR` | 500 | 插件加载失败 |
| `SYSTEM_ERROR` | 500 | 系统内部错误 |

## 速率限制

- **API 请求**: 60 次/分钟
- **WebSocket 连接**: 10 个并发连接/用户

超过限制将返回 `429 Too Many Requests`。

## 示例代码

### Python

```python
import requests

# 创建 Agent
response = requests.post(
    "http://localhost:8000/api/agents",
    json={
        "name": "助手",
        "description": "通用助手",
        "system_prompt": "你是一个有帮助的 AI 助手",
        "temperature": 0.7
    }
)
agent = response.json()
agent_id = agent["id"]

# 创建会话
response = requests.post(
    "http://localhost:8000/api/sessions",
    json={"agent_id": agent_id}
)
session = response.json()
session_id = session["session_id"]

# 发送消息
response = requests.post(
    f"http://localhost:8000/api/sessions/{session_id}/messages",
    json={"message": "你好"}
)
message = response.json()
print(message["content"])
```

### JavaScript

```javascript
// 创建 Agent
const agent = await fetch('http://localhost:8000/api/agents', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        name: '助手',
        description: '通用助手',
        system_prompt: '你是一个有帮助的 AI 助手',
        temperature: 0.7
    })
}).then(r => r.json());

// 创建会话
const session = await fetch('http://localhost:8000/api/sessions', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({agent_id: agent.id})
}).then(r => r.json());

// WebSocket 连接
const ws = new WebSocket(`ws://localhost:8000/ws/chat/${session.session_id}`);

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chunk') {
        console.log(data.content);
    }
};

ws.send(JSON.stringify({
    type: 'message',
    content: '你好'
}));
```

### cURL

```bash
# 创建 Agent
curl -X POST http://localhost:8000/api/agents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "助手",
    "description": "通用助手",
    "system_prompt": "你是一个有帮助的 AI 助手",
    "temperature": 0.7
  }'

# 创建会话
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"agent_id": "agent-123"}'

# 发送消息
curl -X POST http://localhost:8000/api/sessions/session-456/messages \
  -H "Content-Type: application/json" \
  -d '{"message": "你好"}'
```

## 交互式文档

启动应用后，访问以下 URL 查看交互式 API 文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 更新日志

### v1.0.0 (2024-01-01)

- 初始版本发布
- 实现所有核心 API 端点
- 支持 WebSocket 实时通信

## 支持

如有问题，请：

1. 查看 [README.md](README.md)
2. 查看 [DEVELOPER.md](DEVELOPER.md)
3. 提交 GitHub Issue
