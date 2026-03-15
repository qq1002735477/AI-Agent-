# AI Agent 学习平台 · 可视化前端使用手册

本文面向**普通使用者 / 学习者**，介绍如何通过 `frontend/index.html` 这个简易前端，体验整个 AI Agent 学习平台的主要能力。

> 前端是一个纯静态 HTML + JavaScript 页面，不需要构建工具，浏览器直接打开即可使用。

---

## 一、启动方式

1. 确保后端已经启动，并可以访问：
   - 根接口：`http://localhost:8000/`  
   - 文档：`http://localhost:8000/docs`
2. 在文件管理器或 VS Code/Cursor 中打开项目目录：
   - `frontend/index.html`
3. 用浏览器直接打开这个文件：
   - Windows：双击或右键“使用浏览器打开”
   - 或在浏览器里拖入 `index.html`

页面左上角会显示：

- “后端已连接”徽标
- 底部提示当前后端默认地址为 `http://localhost:8000`

> 如果你不是在本机 8000 端口运行后端，请修改 `index.html` 顶部脚本中的 `API_BASE` 常量。

---

## 二、整体界面结构

- **左侧侧边栏**
  - 功能分组导航：对话、记忆、工作流 & 规划、代码执行、模板、插件
  - 当前后端状态提示
- **中间左侧主面板（随导航切换）**
  - 在不同视图下，展示 Agent / Session 管理、记忆、工作流、规划、代码等配置与结果
- **中间右侧聊天面板（固定）**
  - 永远显示当前 `Session` 的对话记录
  - 支持普通请求与 SSE 流式请求两种模式

---

## 三、对话流程（Agent & Session）

对应左侧导航的 **“对话（Agent & Session）”** 视图。

### 1. 创建 Agent

1. 在左侧 `Agents` 区域填写：
   - **名称**：例如“豆包助手”
   - **温度**：控制回答多样性，0.7 为推荐值
   - **系统提示词**：例如“你是一个有耐心的中文 AI 助手，回答要简洁清晰”
2. 点击 **“创建 Agent”**：
   - 接口：`POST /api/agents`
   - 前端会自动刷新列表并选中新建的 Agent
   - 当前 Agent ID 会显示在右侧 `当前 Agent ID` 输入框中

你也可以使用 **“刷新列表”** 按钮重新获取所有 Agent：

- 接口：`GET /api/agents`

### 2. 创建 Session（会话）

1. 确认已选中一个 Agent（当前 Agent ID 有值）
2. 点击 **“基于当前 Agent 创建会话”**：
   - 接口：`POST /api/sessions`
   - 成功后会返回 `session_id`
3. 新创建的 Session 会自动：
   - 选中并显示在 `Sessions` 列表中
   - 填入右侧聊天面板顶部的 `当前 Session ID` 中

你也可以通过 **“刷新会话列表”** 查看所有会话：

- 接口：`GET /api/sessions`

### 3. 发送消息（普通模式）

1. 在右侧聊天面板底部输入框中输入内容，例如：
   - “帮我用一句话解释这个项目是干什么的”
2. 点击 **“发送（HTTP）”**：
   - 接口：`POST /api/sessions/{session_id}/messages`
3. 聊天区域会新增两条消息：
   - 一条是你发送的 `user` 消息
   - 一条是 Agent 返回的 `assistant` 消息

> 输入框支持 `Enter` 发送，`Shift + Enter` 换行。

### 4. 发送消息（流式 SSE 模式）

1. 同样在输入框中输入问题
2. 点击 **“发送（SSE 流）”**：
   - 接口：`POST /api/sessions/{session_id}/messages/stream`
   - 后端通过 **Server-Sent Events** 流式返回 `chunk`
3. 聊天区域会先显示“流式应答开始…”，随后逐步拼接成完整回答并展示。

---

## 四、记忆系统（Memories）

对应左侧导航的 **“记忆（Memories）”** 视图。

### 1. 查看指定会话的记忆

1. 在“Session ID” 输入框中填入一个有效的 `session_id`：
   - 可以从对话视图右侧“当前 Session ID” 拷贝
2. 选择记忆类型（可选）：
   - `short_term` / `long_term` / `episodic`，或留空表示全部
3. 点击 **“加载记忆”**：
   - 接口：`GET /api/sessions/{session_id}/memories?memory_type=...`
4. 下方“现有记忆”列表会显示：
   - 记忆内容
   - 记忆类型
   - 重要性（importance）

### 2. 添加新的记忆

1. 确保已经填写了 `Session ID`
2. 在右侧“新增记忆”中填写：
   - **内容**：例如“用户喜欢 Python & FastAPI”
   - **类型**：默认 `episodic`
   - **重要性**：0~1 之间数字，默认 0.8
3. 点击 **“添加记忆”**：
   - 接口：`POST /api/sessions/{session_id}/memories`
4. 成功后会自动重新加载记忆列表。

---

## 五、工作流 & 规划（Workflows & Planning）

对应左侧导航的 **“工作流 & 规划”** 视图。

### 1. 创建并执行工作流

1. 填写：
   - **工作流名称**：例如“数据分析 Demo”
   - **描述**：一两句话即可
   - **输入数据**：例如“分析这些数据: [1, 2, 3, 4]”
2. 点击 **“创建并执行工作流”**：
   - 接口：
     - `POST /api/workflows` 创建工作流
     - `POST /api/workflows/{workflow_id}/execute` 执行工作流
3. 右侧“执行结果”日志区域会打印：
   - 工作流 ID
   - 执行状态、各节点输出等 JSON 信息

> 页面内部示例工作流包含一个 `agent` 节点和一个 `code_interpreter` 工具节点，体现“Agent + 工具”的组合调用能力。

### 2. 创建执行计划（Planning）

1. 在“任务描述”中输入要拆解的复杂任务，例如：
   - “开发一个简单的待办事项 Web 应用”
2. 点击 **“创建执行计划”**：
   - 接口：`POST /api/planning/create`
3. 下方“规划 / 反思输出”日志中会显示：
   - 计划 ID
   - 子任务列表、依赖关系、预计总耗时等

### 3. 执行最近的计划

1. 在完成“创建执行计划”后，点击 **“执行最近的计划”**：
   - 接口：`POST /api/planning/{plan_id}/execute`
2. 日志区域将更新执行进度和状态。

---

## 六、代码执行（Code Interpreter）

对应左侧导航的 **“代码执行”** 视图。

1. 左侧输入框默认提供一段示例 Python 代码，你也可以自由修改：
   - 支持多行、`print` 输出等
2. 点击 **“执行代码”**：
   - 接口：`POST /api/code/execute`
3. 右侧“执行结果”日志中会展示：
   - `success` 是否成功
   - `stdout` / `stderr`
   - `execution_time` 执行耗时

> 实际后端可配置为 Docker 沙箱环境，用于更安全地运行代码。

---

## 七、提示词模板（Prompt Templates）

对应左侧导航的 **“提示模板”** 视图。

### 1. 创建模板

1. 填写：
   - **模板名称**（name）：例如 `greeting`
   - **描述**：例如“问候模板”
   - **模板内容**：包含 `{{name}}`、`{{product}}` 等变量
   - **变量 JSON**：例如 `{"name": "张三", "product": "AI Agent 平台"}`
2. 点击 **“创建模板”**：
   - 接口：`POST /api/templates`
3. 模板会被保存，右侧可以通过“刷新模板列表”看到所有模板：
   - 接口：`GET /api/templates`

### 2. 渲染模板

1. 确保“模板名称”和“变量 JSON”填写正确
2. 点击 **“渲染模板”**：
   - 接口：`POST /api/templates/{template_name}/render`
3. 右侧“渲染结果”中会显示渲染后的完整文本。

---

## 八、插件管理（Plugins）

对应左侧导航的 **“插件管理”** 视图。

1. 点击 **“刷新插件列表”**：
   - 接口：`GET /api/plugins`
2. 列表会显示：
   - 插件名称、版本、描述
   - 当前是否启用（徽标：启用中 / 未启用）
3. 每个插件右侧提供：
   - **“启用 / 禁用”**：切换插件状态
     - `POST /api/plugins/{plugin_name}/enable`
     - `POST /api/plugins/{plugin_name}/disable`
   - **“重载”**：重新加载插件
     - `POST /api/plugins/{plugin_name}/reload`

---

## 九、常见问题

- **页面提示“后端连接异常”怎么办？**
  - 确认 `python main.py` 是否运行中
  - 确认浏览器能打开 `http://localhost:8000/health`
  - 如后端端口 / 地址不同，请修改 `index.html` 顶部 `API_BASE`

- **对话没有回复 / 报 LLM 错误？**
  - 检查豆包 / ARK 的 API Key 是否配置正确
  - 查看后端终端输出中的错误日志

- **功能很多，看不过来？**
  - 建议按照顺序体验：
    1. “对话（Agent & Session）”
    2. “记忆（Memories）”
    3. “工作流 & 规划”
    4. “代码执行”
    5. “提示词模板”与“插件管理”

---

## 十、下一步可以做什么？

- 把这个前端部署到静态服务器或放到 FastAPI 静态文件下
- 根据自己业务定制表单字段、展示样式
- 将这个简易前端改造成完整的“AI Agent 控制台”或教学 Demo 页面

祝你玩得开心，也欢迎在代码基础上继续扩展你的 AI Agent 产品。

