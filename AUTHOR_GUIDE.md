# AI Agent 学习平台 · 前端集成说明（面向作者 / 开发者）

本文面向**项目作者、二次开发者**，说明本仓库中新增的简易前端（`frontend/index.html`）的设计思路、技术实现与扩展方式，便于你维护或改造这一界面。

---

## 一、整体目标与设计原则

### 1. 目标

- 提供一个**零构建、即开即用**的前端界面，覆盖本项目暴露的大部分核心能力：
  - Agent / Session / 对话
  - 记忆系统（Memories）
  - 工作流（Workflows）
  - 任务规划与反思（Planning / Reflections）
  - 代码执行（Code Interpreter）
  - 提示词模板（Prompt Templates）
  - 插件管理（Plugins）
- 作为 **API 使用参考 / 演示面板 / 教学示例**，而不是完整产品级 UI。

### 2. 设计原则

- **纯静态实现**：仅使用原生 HTML + CSS + 原生 `fetch`，无构建工具、无依赖
- **API 优先**：前端逻辑尽量贴近 `API.md` 描述的接口结构，便于对照理解
- **模块清晰**：左侧导航按功能划分，右侧保留统一的聊天面板
- **轻量美观**：通过自定义 CSS 营造现代化暗色风格，但保持代码可读性

---

## 二、前端文件结构与入口

新增的主要文件/目录：

```text
frontend/
└── index.html         # 单文件前端应用，包含 HTML/CSS/JS

USER_GUIDE.md          # 面向终端用户的使用说明
AUTHOR_GUIDE.md        # 本文，面向作者/开发者
```

> 当前前端不依赖打包流程，可直接用浏览器打开 `frontend/index.html` 体验。

---

## 三、index.html 结构概览

### 1. 布局结构

- `.app`：主容器，包含：
  - `<aside class="sidebar">`：侧边导航与状态栏
  - `<main class="main">`：内容区域（包含左面板与右聊天面板）
- `.content`：使用 CSS Grid 分为两列：
  - 左列：`.panel#panel-left` —— 根据当前视图显示不同功能
  - 右列：固定聊天面板（对话 / SSE 流）

### 2. 视图划分（左侧主面板）

左侧主面板通过多个 `.view` 容器表示不同业务模块：

- `#view-chat`：Agent & Session 管理（核心对话入口）
- `#view-memory`：记忆系统
- `#view-workflow`：工作流 & 规划
- `#view-code`：代码执行
- `#view-templates`：提示词模板
- `#view-plugins`：插件管理

通过导航按钮上的 `data-view` 属性在这些视图间进行显隐切换。

### 3. 样式（CSS）

- 使用 CSS 变量统一主题色、阴影、圆角等：
  - `--bg` / `--card` / `--accent` / `--text-muted` 等
- 主要组件：
  - `.panel`：卡片面板
  - `.list` / `.list-item`：数据列表
  - `.chat-messages` / `.msg-*`：聊天气泡
  - `.log`：日志视图（workflow / planning / code / template 输出）

样式追求平衡：既要现代化，也要便于阅读和修改。

---

## 四、前端状态管理与工具函数

在 `<script>` 中，使用一个简单的全局 `state` 对象管理关键状态：

```js
const state = {
  agents: [],
  sessions: [],
  currentAgentId: "",
  currentSessionId: "",
  lastPlanId: null,
  lastWorkflowId: null,
};
```

辅助函数：

- `$(id)`：简化 `document.getElementById`
- `appendLog(el, text)`：向日志窗口累加文本
- `api(path, options)`：统一封装 `fetch` 请求：
  - 使用 `API_BASE`（当前为 `http://localhost:8000`）
  - 自动加上 `Content-Type: application/json`
  - 统一 JSON 解析和错误提示

> 如需更换后端地址，只需修改顶部的 `API_BASE` 常量。

---

## 五、各功能模块与后端 API 映射

### 1. Agent / Session / 对话

对应 `API.md` 中的 **Agent 管理** 与 **会话管理**。

- **列出 Agent**：`GET /api/agents`
  - 实现：`loadAgents()` 调用 `api("/api/agents")`
  - 渲染：`renderAgents()` 生成 `.list-item` DOM
- **创建 Agent**：`POST /api/agents`
  - 实现：`createAgent()` 组装最小字段（name / description / system_prompt / temperature）
  - 成功后刷新列表并更新 `currentAgentId`

- **列出 Session**：`GET /api/sessions`（假设已有此路由）
  - 实现：`loadSessions()`
- **创建 Session**：`POST /api/sessions`
  - 实现：`createSession()` 以 `currentAgentId` 为入参
  - 将 `session_id` 写入 `chat-session-id`，并更新状态

- **发送消息（非流式）**：`POST /api/sessions/{session_id}/messages`
  - 实现：`sendMessage(false)` 调用 `api(...)`
  - 将 `response.content` 作为 assistant 消息显示

- **发送消息（流式 SSE）**：`POST /api/sessions/{session_id}/messages/stream`
  - 实现：`sendMessage(true)` 使用 `fetch` + `ReadableStream` 手动解析 SSE：
    - 从 `res.body.getReader()` 读取 chunk
    - 使用 `TextDecoder` 解析
    - 按 `\n\n` 拆分 `data: {...}` 帧
    - 累加 `obj.chunk`，遇到 `obj.done` 时落地成一条完整 assistant 消息

### 2. 记忆系统（Memories）

API 对应：

- **获取记忆**：`GET /api/sessions/{session_id}/memories?memory_type=...`
  - 实现：`loadMemories()`
  - 展示字段：`content` / `memory_type` / `importance`
- **添加记忆**：`POST /api/sessions/{session_id}/memories`
  - 实现：`addMemory()` 构造 `{content, memory_type, importance}`

### 3. 工作流（Workflows）与规划（Planning）

- **创建工作流**：`POST /api/workflows`
- **执行工作流**：`POST /api/workflows/{workflow_id}/execute`
  - 实现：`createAndExecuteWorkflow()`
  - 使用一个固定结构的简单 workflow（agent + code_interpreter 节点）

- **创建计划**：`POST /api/planning/create`
- **执行计划**：`POST /api/planning/{plan_id}/execute`
  - 实现：`createPlan()` / `runPlan()`
  - 将 `plan_id` 存在 `state.lastPlanId` 中，方便后续执行

> 如果你在后端改动了字段名或响应结构，需同步调整前端日志打印部分（`appendLog(...)`）。

### 4. 代码执行（Code Interpreter）

- **执行代码**：`POST /api/code/execute`
  - 实现：`runCode()`
  - 请求体：`{ code: string }`
  - 整个响应 JSON 会以格式化文本打印在右侧日志框

### 5. 提示词模板（Prompt Templates）

接口映射：

- `POST /api/templates`：创建模板（name / description / template / variables）
- `GET /api/templates`：列出所有模板
- `POST /api/templates/{template_name}/render`：渲染模板

对应函数：

- `createTemplate()`
- `listTemplates()`
- `renderTemplate()`

### 6. 插件管理（Plugins）

接口映射：

- `GET /api/plugins`：列出插件
- `POST /api/plugins/{plugin_name}/enable`：启用
- `POST /api/plugins/{plugin_name}/disable`：禁用
- `POST /api/plugins/{plugin_name}/reload`：重载

对应函数：

- `listPlugins()`：拉取插件列表并为每个插件挂载按钮点击事件

---

## 六、导航与视图切换机制

- 侧边栏每个按钮都有 `data-view="xxx"` 属性：
  - 例如 `data-view="chat"`、`data-view="memory"` 等
- `switchView(view)` 函数：
  - 控制对应 `.view` 的 `display` 为 `""` 或 `none`
  - 更新导航按钮 `.active` 状态
  - 动态设置顶部标题与描述（`view-title` / `view-subtitle`）

初始化逻辑：

- `initNav()`：为所有导航按钮挂载点击事件
- `initEvents()`：为表单按钮和输入框挂事件处理器
- `init()`：
  - 调用健康检查 `/health`，更新右上角状态标签
  - 加载 Agents / Sessions 列表

---

## 七、与后端配置（豆包 / ARK）的关系

后端配置在 `config/config.yaml` 中做了定制：

```yaml
llm:
  api_base: ${ARK_API_BASE:https://ark.cn-beijing.volces.com/api/v3}
  api_key: ${ARK_API_KEY}
  model_name: ${ARK_MODEL:doubao-seed-2-0-lite-260215}
```

因此：

- 前端并不直接感知模型或 Key，只和 `FastAPI` 提供的 REST / SSE 接口交互
- 只要你在系统环境中正确设置 `ARK_API_KEY`（以及可选的 `ARK_API_BASE` / `ARK_MODEL`），所有前端调用都会通过平台统一走豆包 / ARK

如果将来你要接入其他 LLM（如 OpenAI、Moonshot 等），只需要：

1. 调整 `config.yaml` 中的 `llm` 段落或新增适配层
2. 保持后端 API 契约不变，则前端无需修改

---

## 八、扩展与重构建议

当前前端是“示例级”实现，如果你想进一步产品化，可以考虑：

1. **拆分文件与组件化**
   - 将嵌入在 `index.html` 的 JS 拆成 `frontend/js/*.js`
   - 使用模块化构建（Vite + React / Vue / Svelte 等）
2. **状态管理升级**
   - 使用 URL 中的查询参数或本地存储记录当前 Agent / Session 选择
   - 引入更正式的状态管理（如 Redux / Zustand），支持多标签页同步
3. **错误处理与权限**
   - 在 `api()` 函数中增加统一的错误码处理（如自动刷新 Token、跳转登录页）
   - 配合后端未来的认证方案（JWT / OAuth2）
4. **更丰富的可视化**
   - 工作流执行过程可视化（流程图、时序图）
   - 记忆系统可视化（时间轴 / 权重图）
5. **与 FastAPI 静态文件集成**
   - 在后端 `main.py` 中挂载 `frontend` 为静态目录：
     - 如：`app.mount("/app", StaticFiles(directory="frontend", html=True), name="app")`
   - 这样用户可以通过 `http://localhost:8000/app` 直接访问前端

---

## 九、如何安全地修改

1. **调整 API 地址**
   - 修改顶部常量：`const API_BASE = "http://localhost:8000";`
2. **添加新视图**
   - 在侧边栏增加按钮：`data-view="xxx"`
   - 在 `panel-left` 中新增 `<div id="view-xxx" class="view">` 容器
   - 在 `switchView()` 的 `titles` 映射中增加一项
3. **添加新接口调用**
   - 封装成一个独立的 `async function`，并绑定到对应按钮事件
   - 统一使用 `api()` 来发起请求

> 建议修改前先阅读 `USER_GUIDE.md`，以便从“用户路径”的角度理解交互流程，再回到本文件从“作者角度”进行实现级思考。

---

## 十、总结

通过本次前端扩展，仓库已经具备：

- 一套完整的 **REST + Web 前端 Demo**，适合作为：
  - LLM 应用教学 / 课程项目
  - 自己改造的 Agent Studio 控制台雏形
- 面向用户的 `USER_GUIDE.md`
- 面向作者的 `AUTHOR_GUIDE.md`（本文件）

后续你可以在此基础上：

- 引入更强的 UI 技术栈
- 根据业务需求裁剪/增强功能
- 把这套平台部署到线上环境，作为你自己的 AI Agent 实验场。

