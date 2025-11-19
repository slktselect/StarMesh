# 多租户、RBAC、微服务架构使用指南

## 功能概述

本项目已升级为支持以下功能的企业级架构：

1. ✅ **多租户隔离** - PostgreSQL Schema 级别隔离
2. ✅ **RBAC 权限体系** - 基于角色的访问控制
3. ✅ **微服务架构** - gRPC 服务间通信
4. ✅ **JWT 认证** - Token 包含租户和权限信息
5. ✅ **访问审计** - 完整的操作日志记录
6. ✅ **前后端权限控制** - 前端菜单和操作基于权限显示

## 快速开始

### 1. 启动服务

```bash
# 使用微服务架构启动
docker-compose -f docker-compose.microservices.yml up -d

# 或使用单体架构（开发模式）
docker-compose up -d
```

### 2. 初始化数据

#### 创建租户

```bash
curl -X POST "http://localhost:8000/api/v1/tenants/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试租户",
    "code": "test_tenant",
    "description": "测试租户描述"
  }'
```

#### 创建权限

```bash
# 需要先登录获取 token
TOKEN="your_jwt_token"

# 创建用户管理权限
curl -X POST "http://localhost:8000/api/v1/permissions/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "用户读取",
    "code": "user:read",
    "resource": "user",
    "action": "read"
  }'

curl -X POST "http://localhost:8000/api/v1/permissions/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "用户创建",
    "code": "user:create",
    "resource": "user",
    "action": "create"
  }'
```

#### 创建角色

```bash
curl -X POST "http://localhost:8000/api/v1/roles/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "管理员",
    "code": "admin",
    "description": "管理员角色",
    "permission_ids": [1, 2, 3, 4]
  }'
```

#### 创建用户

```bash
curl -X POST "http://localhost:8000/api/v1/users/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@example.com",
    "password": "password123",
    "role_ids": [1]
  }'
```

### 3. 用户登录

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password123",
    "tenant_id": 1
  }'
```

响应示例：
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "user_id": 1,
  "tenant_id": 1,
  "username": "admin",
  "roles": ["admin"],
  "permissions": ["user:read", "user:create", "task:read", "task:create"]
}
```

### 4. 使用 Token 访问 API

```bash
TOKEN="your_access_token"

# 获取用户列表
curl -X GET "http://localhost:8000/api/v1/users/" \
  -H "Authorization: Bearer $TOKEN"

# 创建任务
curl -X POST "http://localhost:8000/api/v1/tasks/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试任务",
    "description": "这是一个测试任务",
    "priority": 1
  }'
```

## 前端使用

### 1. 登录

访问 http://localhost:5173/login

输入：
- 租户ID（可选，留空使用默认租户）
- 用户名
- 密码

### 2. 权限控制

前端会根据用户权限自动：
- 显示/隐藏菜单项
- 显示/隐藏操作按钮
- 控制页面访问

### 3. 多租户切换

当前版本通过登录时指定租户ID实现多租户。未来版本可支持租户切换功能。

## 权限说明

### 权限格式

```
{resource}:{action}
```

### 预定义权限

#### 用户管理
- `user:read` - 查看用户
- `user:create` - 创建用户
- `user:update` - 更新用户
- `user:delete` - 删除用户

#### 任务管理
- `task:read` - 查看任务
- `task:create` - 创建任务
- `task:update` - 更新任务
- `task:delete` - 删除任务

#### 角色管理
- `role:read` - 查看角色
- `role:create` - 创建角色
- `role:update` - 更新角色
- `role:delete` - 删除角色

#### 权限管理
- `permission:read` - 查看权限
- `permission:create` - 创建权限

## 微服务架构

### 服务列表

1. **api_gateway** - API 网关（主入口）
   - HTTP: 8000
   - gRPC: 50051

2. **auth-service** - 认证服务
   - gRPC: 50052

3. **user-service** - 用户服务
   - gRPC: 50053

4. **task-service** - 任务服务
   - gRPC: 50054

### gRPC 调用示例

服务间通过 gRPC 调用时，会自动传递租户上下文：

```python
metadata = (
    ("x-tenant-id", str(tenant_id)),
    ("x-user-id", str(user_id)),
    ("x-permissions", ",".join(permissions)),
)
```

## 数据库 Schema 隔离

### 查看租户 Schema

```sql
-- 连接到 PostgreSQL
psql -U postgres -d fastapi_db

-- 查看所有 Schema
\dn

-- 切换到租户 Schema
SET search_path TO tenant_1, public;

-- 查看租户数据
SELECT * FROM users;
```

### 创建新租户 Schema

系统会在创建租户时自动创建对应的 Schema。也可以手动创建：

```sql
CREATE SCHEMA tenant_2;
-- 然后在租户 Schema 中创建表
```

## 审计日志

所有 API 请求都会记录到 `audit_logs` 表中，包含：
- 租户ID
- 用户ID
- 操作类型（HTTP Method）
- 资源路径
- IP地址
- 用户代理
- 响应状态码
- 时间戳

### 查询审计日志

```sql
SELECT * FROM tenant_1.audit_logs 
ORDER BY created_at DESC 
LIMIT 100;
```

## 安全建议

1. **生产环境配置**
   - 修改 `JWT_SECRET_KEY`
   - 使用强密码
   - 启用 HTTPS
   - 配置防火墙

2. **权限管理**
   - 遵循最小权限原则
   - 定期审查权限分配
   - 及时撤销离职员工权限

3. **监控告警**
   - 监控异常访问
   - 设置失败登录告警
   - 定期检查审计日志

## 故障排查

### 1. 无法登录

- 检查租户是否存在
- 检查用户是否激活
- 检查密码是否正确
- 查看后端日志

### 2. 权限不足

- 检查用户角色
- 检查角色权限
- 确认 Token 中的权限信息

### 3. 跨租户访问

- 检查中间件是否正确提取租户信息
- 检查数据库查询是否添加租户过滤
- 查看审计日志确认请求来源

## 开发指南

### 添加新接口

参考 `backend/app/api/v1/endpoints/users.py` 的实现：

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
3. 前端使用 `hasPermission` 检查权限

### 添加新服务

1. 定义 proto 文件（`backend/proto/xxx.proto`）
2. 生成代码：`cd backend && make proto`
3. 实现服务类
4. 在 docker-compose 中配置服务

## 更多信息

- 详细架构说明：查看 `ARCHITECTURE.md`
- API 文档：访问 http://localhost:8000/docs
- 快速开始：查看 `QUICKSTART.md`

