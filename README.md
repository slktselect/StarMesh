# FastAPI 高并发项目

一个支持高并发、分布式部署的 FastAPI 全栈项目，包含后端 API、前端界面、异步任务处理、数据同步等功能。

## 项目特性

- ✅ **FastAPI 高并发支持** - 使用异步编程和连接池优化
- ✅ **PostgreSQL 持久化存储** - 使用 SQLAlchemy ORM 和异步驱动
- ✅ **Celery 异步任务** - 支持异步任务和定时任务
- ✅ **ClickHouse CDC 同步** - 自动同步数据到 ClickHouse 进行聚合查询
- ✅ **Redis 任务队列** - 使用 Redis 作为 Celery 的消息代理
- ✅ **分布式部署支持** - 支持多实例部署
- ✅ **雪花算法 ID 生成** - 确保分布式环境下 ID 唯一性
- ✅ **前后端分离** - React + TypeScript + Vite 前端

## 项目结构

```
.
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── api/            # API 路由
│   │   ├── core/           # 核心配置（配置、日志、雪花算法）
│   │   ├── db/             # 数据库模型和连接
│   │   ├── services/       # 业务服务
│   │   ├── tasks/          # Celery 任务
│   │   └── main.py         # 应用入口
│   ├── requirements.txt    # Python 依赖
│   └── Dockerfile          # 后端 Docker 镜像
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── components/     # React 组件
│   │   ├── pages/          # 页面组件
│   │   ├── services/       # API 服务
│   │   └── App.tsx         # 应用入口
│   ├── package.json        # 前端依赖
│   └── Dockerfile          # 前端 Docker 镜像
├── clickhouse/             # ClickHouse 初始化脚本
├── docker-compose.yml      # Docker Compose 配置
└── README.md              # 项目说明

```

## 快速开始

### 前置要求

- Docker 和 Docker Compose
- 或 Python 3.11+ 和 Node.js 18+

### 使用 Docker Compose（推荐）

1. 克隆项目到本地

2. 启动所有服务：
```bash
docker-compose up -d
```

3. 访问应用：
   - 前端: http://localhost:5173 (开发模式) 或 http://localhost:80 (生产模式)
   - 后端 API: http://localhost:8000
   - API 文档: http://localhost:8000/docs

4. 高级形态：

| 场景 | 命令 |
| --- | --- |
| 启动微服务 & gRPC | `docker-compose -f docker-compose.microservices.yml up -d` |
| 启动 Kafka / NATS 总线 | `docker-compose -f docker-compose.streaming.yml up -d` |
| 生产环境一键部署 | `docker-compose -f docker-compose.prod.yml up -d` |

### 本地开发

#### 后端开发

1. 进入后端目录：
```bash
cd backend
```

2. 创建虚拟环境：
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

4. 配置环境变量（复制 `.env.example` 为 `.env` 并修改）

5. 启动服务：
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

6. 启动 Celery Worker：
```bash
celery -A app.celery_app worker --loglevel=info
```

7. 启动 Celery Beat（定时任务）：
```bash
celery -A app.celery_app beat --loglevel=info
```

#### 前端开发

1. 进入前端目录：
```bash
cd frontend
```

2. 安装依赖：
```bash
npm install
```

3. 启动开发服务器：
```bash
npm run dev
```

## 服务说明

### 后端服务

- **FastAPI 应用**: 主 API 服务，支持高并发
- **Celery Worker**: 异步任务处理
- **Celery Beat**: 定时任务调度

### 数据存储

- **PostgreSQL**: 主数据库，用于持久化存储
- **Redis**: 任务队列和缓存
- **ClickHouse**: 分析数据库，用于聚合查询

## API 端点

### 用户管理
- `GET /api/v1/users/` - 获取用户列表
- `POST /api/v1/users/` - 创建用户
- `GET /api/v1/users/{user_id}` - 获取单个用户

### 任务管理
- `GET /api/v1/tasks/` - 获取任务列表
- `POST /api/v1/tasks/` - 创建任务
- `GET /api/v1/tasks/{task_id}` - 获取单个任务
- `PUT /api/v1/tasks/{task_id}` - 更新任务
- `DELETE /api/v1/tasks/{task_id}` - 删除任务

## 分布式部署

### 雪花算法配置

在分布式部署时，需要为每个实例配置不同的 `SNOWFLAKE_WORKER_ID`：

```env
# 实例 1
SNOWFLAKE_WORKER_ID=1
SNOWFLAKE_DATACENTER_ID=1

# 实例 2
SNOWFLAKE_WORKER_ID=2
SNOWFLAKE_DATACENTER_ID=1
```

### 扩展服务

可以通过 Docker Compose 扩展多个后端实例：

```yaml
backend-1:
  # ... 配置
  environment:
    SNOWFLAKE_WORKER_ID: 1

backend-2:
  # ... 配置
  environment:
    SNOWFLAKE_WORKER_ID: 2
```

## 性能优化

1. **数据库连接池**: 已配置连接池大小和溢出
2. **异步处理**: 使用异步 I/O 提高并发能力
3. **Celery 并发**: 可调整 Worker 并发数
4. **Redis 缓存**: 可用于缓存热点数据
5. **ClickHouse 聚合**: 大数据量聚合查询使用 ClickHouse

## 开发建议

1. 使用环境变量管理配置
2. 生产环境使用 HTTPS
3. 配置适当的日志级别
4. 定期备份数据库
5. 监控服务健康状态

## 许可证

MIT License

