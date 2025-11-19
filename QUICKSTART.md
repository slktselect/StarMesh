# 快速开始指南

## 使用 Docker Compose 启动（推荐）

### 1. 启动所有服务（生产模式）

```bash
docker-compose --profile prod up -d
```

这将启动：
- PostgreSQL 数据库 (端口 5432)
- Redis (端口 6379)
- ClickHouse (端口 8123, 9000)
- FastAPI 后端 (端口 8000)
- Celery Worker
- Celery Beat
- React 前端 (端口 80)

### 2. 启动开发模式（包含前端开发服务器）

```bash
docker-compose --profile dev up -d
```

### 3. 查看服务状态

```bash
docker-compose ps
```

### 4. 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f celery_worker
```

### 5. 停止服务

```bash
docker-compose down
```

### 6. 停止并删除数据卷

```bash
docker-compose down -v
```

## 本地开发

### 后端开发

1. **安装依赖**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，修改数据库连接等配置
```

3. **启动 PostgreSQL、Redis、ClickHouse**
```bash
# 使用 Docker 启动基础服务
docker-compose up -d postgres redis clickhouse
```

4. **启动 FastAPI 服务**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. **启动 Celery Worker（新终端）**
```bash
celery -A app.celery_app worker --loglevel=info
```

6. **启动 Celery Beat（新终端）**
```bash
celery -A app.celery_app beat --loglevel=info
```

### 前端开发

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm run dev
```

前端将在 http://localhost:5173 启动

## 访问服务

- **前端界面**: http://localhost:80 (生产) 或 http://localhost:5173 (开发)
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **ClickHouse HTTP**: http://localhost:8123

## 测试 API

### 创建用户
```bash
curl -X POST "http://localhost:8000/api/v1/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123"
  }'
```

### 获取用户列表
```bash
curl "http://localhost:8000/api/v1/users/"
```

### 创建任务
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试任务",
    "description": "这是一个测试任务",
    "priority": 1
  }'
```

## 常见问题

### 1. 端口被占用

如果端口被占用，可以修改 `docker-compose.yml` 中的端口映射。

### 2. 数据库连接失败

确保 PostgreSQL 服务已启动并健康：
```bash
docker-compose ps postgres
```

### 3. Celery 任务不执行

检查 Redis 连接和 Celery Worker 日志：
```bash
docker-compose logs celery_worker
```

### 4. 前端无法连接后端

检查 CORS 配置和后端服务是否正常运行。

## 生产部署建议

1. 修改默认密码
2. 使用环境变量管理敏感信息
3. 配置 HTTPS
4. 设置适当的日志级别
5. 配置数据库备份
6. 使用反向代理（如 Nginx）
7. 配置监控和告警

