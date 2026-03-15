# AI Agent 学习平台 - 前端

这是 AI Agent 学习平台的前端 Web 界面，使用 React + TypeScript + Vite 构建。

## 功能特性

- **对话界面**: 与 AI Agent 进行实时对话，支持 WebSocket 流式响应
- **Agent 管理**: 创建、编辑和配置 AI Agent
- **记忆系统**: 查看和搜索 Agent 的记忆数据
- **工作流编排**: 创建和执行工作流
- **插件管理**: 启用、禁用和重载插件
- **规划与反思**: 查看 Agent 的规划和反思记录

## 安装和运行

### 安装依赖

```bash
cd frontend
npm install
```

### 开发模式

```bash
npm run dev
```

前端将在 http://localhost:3000 启动，并自动代理 API 请求到后端 (http://localhost:8000)。

### 构建生产版本

```bash
npm run build
```

构建产物将输出到 `dist` 目录。

### 预览生产版本

```bash
npm run preview
```

## 项目结构

```
frontend/
├── src/
│   ├── api/              # API 客户端
│   │   └── client.ts     # Axios 配置和 API 接口
│   ├── components/       # 可复用组件
│   │   ├── AgentSelector.tsx
│   │   ├── MessageInput.tsx
│   │   ├── MessageList.tsx
│   │   └── SessionSidebar.tsx
│   ├── context/          # React Context
│   │   └── AppContext.tsx
│   ├── pages/            # 页面组件
│   │   ├── ChatPage.tsx
│   │   ├── AgentsPage.tsx
│   │   ├── MemoriesPage.tsx
│   │   ├── WorkflowsPage.tsx
│   │   ├── PluginsPage.tsx
│   │   └── PlanningPage.tsx
│   ├── App.tsx           # 主应用组件
│   ├── App.css           # 全局样式
│   └── main.tsx          # 入口文件
├── index.html            # HTML 模板
├── package.json          # 依赖配置
├── tsconfig.json         # TypeScript 配置
└── vite.config.ts        # Vite 配置
```

## 技术栈

- **React 18**: UI 框架
- **TypeScript**: 类型安全
- **React Router**: 路由管理
- **Axios**: HTTP 客户端
- **Vite**: 构建工具
- **WebSocket**: 实时通信

## API 集成

前端通过 Axios 与后端 FastAPI 服务通信，所有 API 请求都通过 `/api` 前缀代理到后端。

WebSocket 连接用于实时对话功能，连接地址为 `/ws/chat/{session_id}`。

## 开发说明

### 添加新页面

1. 在 `src/pages/` 创建新的页面组件
2. 在 `src/App.tsx` 中添加路由
3. 在导航栏添加链接

### 添加新 API

1. 在 `src/api/client.ts` 中定义接口类型
2. 添加 API 函数
3. 在组件中使用

### 状态管理

使用 React Context API 进行全局状态管理，主要状态包括：
- agents: Agent 列表
- currentAgent: 当前选中的 Agent
- sessions: 会话列表
- currentSession: 当前会话
- messages: 消息列表

## 注意事项

- 确保后端服务在 http://localhost:8000 运行
- WebSocket 连接需要后端支持
- 工作流可视化编辑器是简化版本，完整功能需要集成图形库（如 React Flow）
