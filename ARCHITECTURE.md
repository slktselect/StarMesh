# 系统架构文档

## 架构概述

本项目采用**多租户、RBAC权限控制、微服务架构**设计，支持高并发和分布式部署。

## 核心特性

### 1. 多租户隔离

#### 数据库层隔离
- **PostgreSQL Schema 隔离**：每个租户拥有独立的 Schema
- **逻辑隔离**：所有数据查询自动添加租户过滤条件
- **Schema 命名规则**：`tenant_{tenant_id}`

#### 实现方式
```python
# 租户上下文中间件自动提取租户信息
# 数据库会话自动设置 search_path
await TenantManager.set_search_path(session, schema_name)
```

#### ClickHouse 隔离
- 查询时自动添加租户过滤条件
- 使用租户ID作为分区键

### 2. RBAC 权限体系

#### 权限模型
- **用户 (User)**：系统使用者
- **角色 (Role)**：权限集合
- **权限 (Permission)**：具体操作权限（格式：`resource:action`）
- **菜单 (Menu)**：前端菜单项

#### 权限格式
```
{resource}:{action}
例如：
- user:create
- user:read
- user:update
- user:delete
- task:create
- task:read
```

#### JWT Token 结构
```json
{
  "sub": "用户ID",
  "tenant_id": "租户ID",
  "username": "用户名",
  "roles": ["角色代码列表"],
  "permissions": ["权限代码列表"],
  "iat": "签发时间",
  "exp": "过期时间"
}
```

### 3. 微服务架构

#### 服务划分
1. **API Gateway**：主入口，处理 HTTP 请求
2. **Auth Service**：认证服务（gRPC）
3. **User Service**：用户服务（gRPC）
4. **Task Service**：任务服务（gRPC）
5. **Event Bus Adapter**：对接 Kafka / NATS，用于广播、计费、实时通知

#### 服务间通信
- **协议**：gRPC
- **元数据传递**：租户上下文和权限信息通过 gRPC Metadata 传递
  ```
  x-tenant-id: 租户ID
  x-user-id: 用户ID
  x-permissions: 权限列表（逗号分隔）
  ```

#### 服务发现
- Docker 网络内通过服务名访问
- 配置示例：`USER_SERVICE_GRPC_URL=user-service:50051`

#### 消息队列 / 事件总线升级
- 默认使用 Redis Stream / Celery 作为轻量消息总线
- 广播量级提升后，可一键切换到 **Kafka** 或 **NATS JetStream**
- 按 **租户 ID / 频道** 创建 Topic / Stream：
  - Kafka：`tenant-{tenant_id}.{channel}`
  - NATS：`TENANT.{tenant_id}.{channel}`
- Topic 分区策略：
  - 分区数 ≥ 节点数 × 2（例如 6 节点 → 至少 12 分区）
  - 分区 key：`hash(tenant_id, channel)`
- Consumer Group 按微服务拆分，确保同租户消息顺序
- 提供 `docker-compose.streaming.yml` 与 K8s StatefulSet，支持 Kafka ⟷ NATS 切换

### 4. 安全与可靠性

#### 访问控制
1. **租户隔离**：所有数据查询自动添加租户过滤
2. **权限检查**：接口级别权限验证
3. **越权防护**：跨租户访问自动拦截

#### 审计日志
- 记录所有 API 请求
- 包含：用户ID、租户ID、操作类型、资源、IP地址等
- 存储在 `audit_logs` 表

#### 中间件链
```
请求 → TenantMiddleware → AuditMiddleware → 路由处理
```

#### 负载均衡与粘性
- 外部 LB（Nginx / Envoy / AWS ALB）支持 **基于 JWT / Token 的粘性会话**：
  - 解析 `Authorization` Header 中的 JWT，提取 `sub` 或 `tenant_id`
  - 将 Hash 值写入 Cookie/自定义 Header，实现同一用户 WebSocket 落在同一节点
- Nginx 示例：
  ```nginx
  map $http_authorization $sticky_key {
    default $remote_addr;
    "~*Bearer (?P<token>.+)" $token;
  }
  upstream backend {
    sticky hash=$sticky_key;
    server api_gateway-1:8000;
    server api_gateway-2:8000;
  }
  ```
- K8s 中可使用 Nginx Ingress `nginx.ingress.kubernetes.io/affinity: cookie`

### 5. 数据库分片与复制

- **分片策略**：
  - 优先按租户 Schema 分片
  - 单租户超大时，按主表主键（雪花 ID）`hash(id) % shard_count`
  - 分片数量 ≥ 物理节点数 × 2，预留弹性
- **连接路由**：
  - 元数据表保存 `tenant_id → shard` 映射
  - DB Session Factory 依据映射创建 Engine
- **读写分离**：
  - `writer` 指向主节点，`reader` 通过连接池轮询多个只读副本
  - SQLAlchemy `session.execute(read_statement, execution_options={"schema_translate_map": ...})`
- **副本扩展**：
  - PostgreSQL：使用 Patroni / Stolon / Aurora
  - ClickHouse：使用 ReplicatedMergeTree + Distributed 表
- **一致性保证**：
  - 写请求走主库，读请求可配置 `stale_seconds`，强一致场景强制读主

## 数据库设计

### 多租户 Schema 结构

```
public schema (共享)
├── tenants (租户表)
├── tenant_1 schema (租户1)
│   ├── users
│   ├── roles
│   ├── permissions
│   ├── tasks
│   └── audit_logs
└── tenant_2 schema (租户2)
    └── ...
```

### 关键表结构

#### tenants (共享表)
- id: 租户ID
- name: 租户名称
- code: 租户代码
- schema_name: Schema名称

#### users (租户表)
- id: 用户ID（雪花算法）
- tenant_id: 租户ID
- username: 用户名（租户内唯一）
- email: 邮箱（租户内唯一）
- password_hash: 密码哈希

#### roles (租户表)
- id: 角色ID
- tenant_id: 租户ID
- code: 角色代码（租户内唯一）

#### permissions (租户表)
- id: 权限ID
- tenant_id: 租户ID
- code: 权限代码（租户内唯一）
- resource: 资源标识
- action: 操作类型

## API 设计

### 认证接口

#### POST /api/v1/auth/login
```json
{
  "username": "用户名",
  "password": "密码",
  "tenant_id": 1  // 可选
}
```

响应：
```json
{
  "access_token": "JWT令牌",
  "refresh_token": "刷新令牌",
  "user_id": 1,
  "tenant_id": 1,
  "username": "用户名",
  "roles": ["admin"],
  "permissions": ["user:read", "user:create"]
}
```

### 用户接口

所有用户接口需要：
- Header: `Authorization: Bearer {token}`
- 权限：`user:read`, `user:create`, `user:update`, `user:delete`

### 任务接口

所有任务接口需要：
- Header: `Authorization: Bearer {token}`
- 权限：`task:read`, `task:create`, `task:update`, `task:delete`

## 部署架构

### Docker Compose 服务

```
┌─────────────────┐
│  API Gateway    │ :8000 (HTTP), :50051 (gRPC)
├─────────────────┤
│  Auth Service   │ :50052 (gRPC)
│  User Service   │ :50053 (gRPC)
│  Task Service   │ :50054 (gRPC)
├─────────────────┤
│  Celery Worker  │
│  Celery Beat    │
├─────────────────┤
│  PostgreSQL     │ :5432
│  Redis          │ :6379
│  ClickHouse     │ :8123, :9000
└─────────────────┘
```

### 网络隔离

所有服务在 `fastapi_network` 网络中，通过服务名互相访问。

## 开发指南

### 添加新接口

1. 在对应的 endpoint 文件中添加路由
2. 使用 `require_permission` 装饰器添加权限检查
3. 使用 `get_tenant_db` 获取租户隔离的数据库会话

示例：
```python
@router.post("/", response_model=ModelResponse)
async def create_item(
    item: ItemCreate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("item:create"))
):
    # 实现逻辑
    pass
```

### 添加新权限

1. 在数据库中创建权限记录
2. 将权限分配给角色
3. 将角色分配给用户

### 添加新服务

1. 定义 proto 文件
2. 生成 gRPC 代码：`make proto`
3. 实现服务类
4. 在 docker-compose 中添加服务配置

## 性能优化

1. **连接池**：数据库连接池大小 20，最大溢出 40
2. **异步处理**：所有 I/O 操作使用异步
3. **缓存**：Redis 缓存热点数据
4. **分页**：所有列表接口支持分页
5. **索引**：关键字段建立索引（tenant_id, user_id 等）

## 安全建议

1. **生产环境**：
   - 修改 JWT_SECRET_KEY
   - 使用 HTTPS
   - 配置防火墙规则
   - 定期备份数据库

2. **权限最小化**：
   - 用户只分配必要的权限
   - 定期审查权限分配

3. **审计监控**：
   - 定期检查审计日志
   - 设置异常访问告警

4. **弹性扩展**：
    - 事件总线：Kafka / NATS 分区扩容
    - 数据库：按照分片映射滑动扩展，读写分离
    - 负载均衡：启用粘性会话，保障 WebSocket 稳定

