# AI Agent Learning Platform - 部署指南

本文档提供 AI Agent 学习平台的详细部署说明，包括开发环境和生产环境的部署方案。

## 目录

- [系统要求](#系统要求)
- [开发环境部署](#开发环境部署)
- [生产环境部署](#生产环境部署)
- [数据库配置](#数据库配置)
- [环境变量配置](#环境变量配置)
- [监控和日志](#监控和日志)
- [故障排除](#故障排除)

## 系统要求

### 最低配置

- **CPU**: 2 核心
- **内存**: 4GB RAM
- **存储**: 20GB 可用空间
- **操作系统**: Linux (Ubuntu 20.04+), macOS, Windows 10+

### 推荐配置（生产环境）

- **CPU**: 4+ 核心
- **内存**: 8GB+ RAM
- **存储**: 50GB+ SSD
- **操作系统**: Linux (Ubuntu 22.04 LTS)

### 软件依赖

- Python 3.10+
- Docker 20.10+
- Docker Compose 2.0+
- Git

## 开发环境部署

### 方式一：本地开发

#### 1. 克隆仓库

```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

#### 2. 创建虚拟环境

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

#### 3. 安装依赖

```bash
pip install -r requirements.txt
```

#### 4. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置必要的环境变量：

```env
OPENAI_API_KEY=your-api-key-here
OPENAI_API_BASE=https://api.openai.com/v1
DATABASE_URL=sqlite:///./data/ai_agent_platform.db
LOG_LEVEL=DEBUG
```

#### 5. 初始化数据库

```bash
python -c "from src.database.connection import init_db; init_db()"
```

#### 6. 启动应用

```bash
python main.py
```

访问 `http://localhost:8000/docs` 查看 API 文档。

### 方式二：Docker 开发环境

#### 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件
```

#### 2. 启动开发容器

```bash
docker-compose -f docker-compose.dev.yml up
```

这将启动：
- 后端服务（带热重载）: `http://localhost:8000`
- 前端服务: `http://localhost:3000`
- Chroma 向量数据库: `http://localhost:8001`

#### 3. 查看日志

```bash
# 查看所有服务日志
docker-compose -f docker-compose.dev.yml logs -f

# 查看特定服务日志
docker-compose -f docker-compose.dev.yml logs -f backend
```

#### 4. 停止服务

```bash
docker-compose -f docker-compose.dev.yml down
```

## 生产环境部署

### 方式一：Docker Compose 部署（推荐）

#### 1. 准备服务器

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### 2. 克隆代码

```bash
git clone <repository-url>
cd ai-agent-learning-platform
```

#### 3. 配置生产环境

```bash
cp .env.production .env
```

编辑 `.env` 文件，设置生产环境变量：

```env
# 数据库配置
DATABASE_URL=postgresql://aiagent:STRONG_PASSWORD@postgres:5432/ai_agent_platform
POSTGRES_USER=aiagent
POSTGRES_PASSWORD=STRONG_PASSWORD
POSTGRES_DB=ai_agent_platform

# LLM API 配置
OPENAI_API_KEY=your-production-api-key
OPENAI_API_BASE=https://api.openai.com/v1

# 安全配置
SECRET_KEY=generate-a-strong-secret-key-here

# 应用配置
ENVIRONMENT=production
LOG_LEVEL=INFO
```

**重要**: 请务必修改所有密码和密钥！

#### 4. 构建和启动服务

```bash
# 构建镜像
docker-compose build

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

#### 5. 初始化数据库

```bash
# 进入后端容器
docker-compose exec backend bash

# 运行数据库初始化
python -c "from src.database.connection import init_db; init_db()"

# 退出容器
exit
```

#### 6. 验证部署

```bash
# 检查健康状态
curl http://localhost:8000/health

# 访问 API 文档
# 浏览器打开: http://your-server-ip:8000/docs
```

### 方式二：Kubernetes 部署

（待补充 Kubernetes 部署配置）

## 数据库配置

### SQLite（开发环境）

```yaml
database:
  url: sqlite:///./data/ai_agent_platform.db
```

### PostgreSQL（推荐生产环境）

#### 1. 安装 PostgreSQL

```bash
sudo apt install postgresql postgresql-contrib
```

#### 2. 创建数据库和用户

```bash
sudo -u postgres psql

CREATE DATABASE ai_agent_platform;
CREATE USER aiagent WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE ai_agent_platform TO aiagent;
\q
```

#### 3. 配置连接

```yaml
database:
  url: postgresql://aiagent:your_password@localhost:5432/ai_agent_platform
  pool_size: 20
  max_overflow: 10
```

### MySQL（可选）

#### 1. 安装 MySQL

```bash
sudo apt install mysql-server
```

#### 2. 创建数据库和用户

```bash
sudo mysql

CREATE DATABASE ai_agent_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aiagent'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON ai_agent_platform.* TO 'aiagent'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

#### 3. 配置连接

```yaml
database:
  url: mysql+pymysql://aiagent:your_password@localhost:3306/ai_agent_platform
```

## 环境变量配置

### 必需变量

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | `sk-...` |
| `DATABASE_URL` | 数据库连接 URL | `postgresql://...` |
| `SECRET_KEY` | 应用密钥 | 随机生成的强密钥 |

### 可选变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPENAI_API_BASE` | LLM API 端点 | `https://api.openai.com/v1` |
| `LOG_LEVEL` | 日志级别 | `INFO` |
| `ENVIRONMENT` | 运行环境 | `production` |

### 生成安全密钥

```bash
# 使用 Python 生成
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 使用 OpenSSL 生成
openssl rand -base64 32
```

## 反向代理配置

### Nginx 配置

项目已包含 Nginx 配置文件 `nginx/nginx.conf`。如果使用独立的 Nginx：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

### SSL/TLS 配置

使用 Let's Encrypt 获取免费 SSL 证书：

```bash
# 安装 Certbot
sudo apt install certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

## 监控和日志

### 日志位置

- **应用日志**: `./logs/app.log`
- **Docker 日志**: `docker-compose logs`

### 查看日志

```bash
# 实时查看应用日志
tail -f logs/app.log

# 查看 Docker 服务日志
docker-compose logs -f backend

# 查看最近 100 行日志
docker-compose logs --tail=100 backend
```

### 日志轮转

应用已配置自动日志轮转：
- 单个日志文件最大 10MB
- 保留最近 5 个日志文件

### 监控指标

建议监控以下指标：

- **系统指标**: CPU、内存、磁盘使用率
- **应用指标**: API 响应时间、请求数、错误率
- **数据库指标**: 连接数、查询性能
- **LLM 指标**: API 调用次数、令牌使用量

## 备份和恢复

### 数据库备份

#### PostgreSQL

```bash
# 备份
docker-compose exec postgres pg_dump -U aiagent ai_agent_platform > backup.sql

# 恢复
docker-compose exec -T postgres psql -U aiagent ai_agent_platform < backup.sql
```

#### SQLite

```bash
# 备份
cp data/ai_agent_platform.db data/ai_agent_platform.db.backup

# 恢复
cp data/ai_agent_platform.db.backup data/ai_agent_platform.db
```

### 向量数据库备份

```bash
# 备份 Chroma 数据
tar -czf chroma_backup.tar.gz data/chroma/

# 恢复
tar -xzf chroma_backup.tar.gz -C data/
```

### 自动备份脚本

```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/path/to/backups"

# 备份数据库
docker-compose exec postgres pg_dump -U aiagent ai_agent_platform > "$BACKUP_DIR/db_$DATE.sql"

# 备份向量数据库
tar -czf "$BACKUP_DIR/chroma_$DATE.tar.gz" data/chroma/

# 删除 30 天前的备份
find "$BACKUP_DIR" -name "*.sql" -mtime +30 -delete
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete
```

设置定时任务：

```bash
# 编辑 crontab
crontab -e

# 每天凌晨 2 点执行备份
0 2 * * * /path/to/backup.sh
```

## 性能优化

### 数据库优化

1. **连接池配置**

```yaml
database:
  pool_size: 20
  max_overflow: 10
  pool_timeout: 30
  pool_recycle: 3600
```

2. **索引优化**

确保常用查询字段已建立索引。

3. **查询优化**

使用 `EXPLAIN` 分析慢查询。

### 应用优化

1. **增加 Worker 数量**

```bash
uvicorn main:app --workers 4
```

2. **启用缓存**

配置 Redis 缓存（可选）。

3. **异步处理**

使用异步任务队列处理耗时操作。

## 故障排除

### 常见问题

#### 1. 数据库连接失败

**症状**: `sqlalchemy.exc.OperationalError`

**解决方案**:
- 检查数据库服务是否运行
- 验证连接字符串是否正确
- 确认数据库用户权限

```bash
# 检查 PostgreSQL 状态
docker-compose ps postgres

# 查看数据库日志
docker-compose logs postgres
```

#### 2. LLM API 调用失败

**症状**: `LLM API Error`

**解决方案**:
- 验证 API 密钥是否正确
- 检查网络连接
- 确认 API 配额

```bash
# 测试 API 连接
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

#### 3. 容器启动失败

**症状**: 容器反复重启

**解决方案**:

```bash
# 查看容器日志
docker-compose logs backend

# 检查容器状态
docker-compose ps

# 重新构建镜像
docker-compose build --no-cache backend
docker-compose up -d
```

#### 4. 内存不足

**症状**: 容器被 OOM Killer 终止

**解决方案**:
- 增加服务器内存
- 限制容器内存使用
- 优化应用内存使用

```yaml
# docker-compose.yml
services:
  backend:
    mem_limit: 2g
    mem_reservation: 1g
```

#### 5. 磁盘空间不足

**症状**: 写入失败

**解决方案**:

```bash
# 清理 Docker 资源
docker system prune -a

# 清理日志
find logs/ -name "*.log" -mtime +7 -delete

# 清理旧的数据库备份
find backups/ -mtime +30 -delete
```

### 调试模式

启用调试模式获取更详细的日志：

```bash
# 设置环境变量
export LOG_LEVEL=DEBUG

# 或在 .env 文件中
LOG_LEVEL=DEBUG
```

### 获取帮助

如果遇到问题：

1. 查看日志文件
2. 检查 GitHub Issues
3. 提交新的 Issue，包含：
   - 错误信息
   - 日志输出
   - 环境信息
   - 复现步骤

## 安全建议

1. **定期更新依赖**

```bash
pip list --outdated
pip install -U package-name
```

2. **使用强密码**

所有密码至少 16 个字符，包含大小写字母、数字和特殊字符。

3. **限制网络访问**

使用防火墙限制不必要的端口访问。

4. **启用 HTTPS**

生产环境必须使用 HTTPS。

5. **定期备份**

设置自动备份并定期测试恢复流程。

6. **监控日志**

定期检查日志中的异常活动。

## 升级指南

### 升级步骤

1. **备份数据**

```bash
./backup.sh
```

2. **拉取最新代码**

```bash
git pull origin main
```

3. **更新依赖**

```bash
pip install -r requirements.txt --upgrade
```

4. **运行数据库迁移**

```bash
alembic upgrade head
```

5. **重启服务**

```bash
docker-compose down
docker-compose up -d
```

6. **验证升级**

```bash
curl http://localhost:8000/health
```

## 扩展阅读

- [开发者指南](DEVELOPER.md)
- [API 文档](http://localhost:8000/docs)
- [架构设计](.kiro/specs/ai-agent-learning-platform/design.md)
- [需求文档](.kiro/specs/ai-agent-learning-platform/requirements.md)
