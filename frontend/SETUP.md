# 前端设置指南

## 快速开始

### 1. 安装 Node.js

确保已安装 Node.js 18+ 和 npm。

检查版本:
```bash
node --version
npm --version
```

### 2. 安装依赖

```bash
cd frontend
npm install
```

### 3. 启动开发服务器

```bash
npm run dev
```

前端将在 http://localhost:3000 启动。

### 4. 启动后端服务

在另一个终端窗口中，启动后端 FastAPI 服务:

```bash
cd ..
python main.py
```

后端将在 http://localhost:8000 启动。

## 验证安装

1. 打开浏览器访问 http://localhost:3000
2. 你应该看到 AI Agent 平台的导航栏
3. 尝试访问不同的页面（对话、Agent 管理等）

## 常见问题

### 端口冲突

如果 3000 端口被占用，可以修改 `vite.config.ts` 中的端口:

```typescript
server: {
  port: 3001,  // 改为其他端口
  ...
}
```

### API 连接失败

确保:
1. 后端服务正在运行 (http://localhost:8000)
2. 检查 `vite.config.ts` 中的代理配置
3. 查看浏览器控制台的错误信息

### WebSocket 连接失败

确保:
1. 后端 WebSocket 端点已实现 (`/ws/chat/{session_id}`)
2. 检查浏览器控制台的 WebSocket 错误
3. 确认防火墙没有阻止 WebSocket 连接

## 生产部署

### 构建

```bash
npm run build
```

### 部署静态文件

构建后的文件在 `dist` 目录，可以部署到:
- Nginx
- Apache
- Vercel
- Netlify
- 任何静态文件服务器

### Nginx 配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /path/to/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
    }
}
```

## 开发技巧

### 热重载

Vite 提供快速的热模块替换 (HMR)，修改代码后会自动刷新。

### TypeScript 检查

```bash
npx tsc --noEmit
```

### 代码格式化

建议安装 Prettier 和 ESLint:

```bash
npm install -D prettier eslint
```

## 下一步

- 根据需求自定义样式
- 添加更多功能页面
- 集成图形库实现完整的工作流编辑器
- 添加用户认证
- 优化性能和用户体验
