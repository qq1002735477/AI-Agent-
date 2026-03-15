# AI Agent Learning Platform - 快速开始

本指南帮助你在 5 分钟内启动并运行 AI Agent 学习平台。

## 前置要求

- Docker 和 Docker Compose
- OpenAI API 密钥

## 快速启动步骤

### 1. 克隆仓库

```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，添加你的 OpenAI API 密钥：

```env
OPENAI_API_KEY=sk-your-api-key-here
```

### 3. 启动服务

```bash
# 开发环境
docker-compose -f docker-compose.dev.yml up

# 或生产环境
docker-compose up -d
```

### 4. 访问应用

- **前端界面**: http://localhost:3000
- **API 文档**: http://localhost:8000/docs
- **后端 API**: http://localhost:8000

## 第一次使用

### 创建你的第一个 Agent

1. 打开浏览器访问 http://localhost:3000
2. 点击 "Agents" 页面
3. 点击 "创建 Agent" 按钮
4. 填写 Agent 信息：
   - 名称: "我的助手"
   - 描述: "一个通用助手"
   - 系统提示词: "你是一个有帮助的 AI 助手"
5. 点击 "保存"

### 开始对话

1. 返回 "Chat" 页面
2. 从下拉菜单选择刚创建的 Agent
3. 点击 "新建会话"
4. 在输入框输入消息，例如 "你好"
5. 按回车发送，查看 Agent 的响应

## 常用命令

### Docker 命令

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 重启服务
docker-compose restart

# 清理所有数据（谨慎使用）
docker-compose down -v
```

### 本地开发命令

```bash
# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 启动后端
python main.py

# 运行测试
pytest

# 代码格式化
black src/ tests/
```

## 使用示例

### 示例 1: 简单对话

```python
import requests

# 创建 Agent
agent = requests.post("http://localhost:8000/api/agents", json={
    "name": "助手",
    "system_prompt": "你是一个有帮助的 AI 助手"
}).json()

# 创建会话
session = requests.post("http://localhost:8000/api/sessions", json={
    "agent_id": agent["id"]
}).json()

# 发送消息
response = requests.post(
    f"http://localhost:8000/api/sessions/{session['session_id']}/messages",
    json={"message": "什么是人工智能？"}
).json()

print(response["content"])
```

### 示例 2: 使用工具

```python
# 创建带工具的 Agent
agent = requests.post("http://localhost:8000/api/agents", json={
    "name": "计算助手",
    "system_prompt": "你是一个数学助手，可以进行计算",
    "tool_ids": ["calculator"]
}).json()

# 创建会话并发送需要计算的消息
session = requests.post("http://localhost:8000/api/sessions", json={
    "agent_id": agent["id"]
}).json()

response = requests.post(
    f"http://localhost:8000/api/sessions/{session['session_id']}/messages",
    json={"message": "计算 123 * 456"}
).json()

print(response["content"])
```

### 示例 3: 代码执行

```python
# 执行 Python 代码
result = requests.post("http://localhost:8000/api/code/execute", json={
    "code": """
import numpy as np
data = np.array([1, 2, 3, 4, 5])
mean = np.mean(data)
print(f"平均值: {mean}")
"""
}).json()

print(result["stdout"])  # 输出: 平均值: 3.0
```

### 示例 4: WebSocket 实时对话

```javascript
// 连接 WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/chat/session-id');

// 接收消息
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chunk') {
        // 流式输出每个文字块
        console.log(data.content);
    } else if (data.type === 'done') {
        console.log('消息完成');
    }
};

// 发送消息
ws.send(JSON.stringify({
    type: 'message',
    content: '你好，请介绍一下自己'
}));
```

## 常见问题

### Q: 启动失败，提示端口被占用

A: 修改 `docker-compose.yml` 中的端口映射，或停止占用端口的服务。

```yaml
ports:
  - "8080:8000"  # 将 8000 改为 8080
```

### Q: LLM API 调用失败

A: 检查以下几点：
1. `.env` 文件中的 `OPENAI_API_KEY` 是否正确
2. 网络连接是否正常
3. API 配额是否充足

### Q: 如何查看日志

A: 使用以下命令：

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend

# 查看最近 100 行日志
docker-compose logs --tail=100 backend
```

### Q: 如何重置数据

A: 停止服务并删除数据卷：

```bash
docker-compose down -v
docker-compose up -d
```

## 下一步

- 阅读 [DEVELOPER.md](DEVELOPER.md) 了解如何扩展平台
- 阅读 [DEPLOYMENT.md](DEPLOYMENT.md) 了解生产环境部署
- 阅读 [API.md](API.md) 了解完整的 API 文档
- 查看 `examples/` 目录中的示例代码

## 获取帮助

- 查看 [README.md](README.md) 了解项目概述
- 提交 GitHub Issue 报告问题
- 查看 API 文档: http://localhost:8000/docs

## 许可证

[添加许可证信息]
