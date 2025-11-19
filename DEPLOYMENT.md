# 部署指南

## 快速部署

### 1. 准备环境

```bash
# 克隆项目
git clone <repository-url>
cd fast_sjdrfbg

# 复制配置文件
cp .env.prod.example .env.prod
cp backend/config/config.yaml.example backend/config/config.prod.yaml

# 编辑配置文件
vim .env.prod
vim backend/config/config.prod.yaml
```

### 2. 配置 SSL 证书

#### 方式一：使用 Let's Encrypt（推荐）

```bash
# 安装 certbot
sudo apt-get update
sudo apt-get install certbot

# 生成证书
sudo certbot certonly --standalone -d yourdomain.com

# 复制证书到项目目录
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/key.pem
sudo chmod 644 nginx/ssl/cert.pem
sudo chmod 600 nginx/ssl/key.pem
```

#### 方式二：使用自签名证书（仅测试）

```bash
# 生成自签名证书
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem \
  -out nginx/ssl/cert.pem
```

### 3. 一键部署

```bash
# 赋予执行权限
chmod +x scripts/deploy.sh

# 执行部署
./scripts/deploy.sh
```

### 4. 手动部署

```bash
# 构建镜像
docker-compose -f docker-compose.prod.yml build

# 启动服务
docker-compose -f docker-compose.prod.yml up -d

# 查看日志
docker-compose -f docker-compose.prod.yml logs -f

# 检查服务状态
docker-compose -f docker-compose.prod.yml ps
```

## 环境配置

### 开发环境

```bash
docker-compose up -d
```

### 生产环境

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## 配置说明

### 环境变量配置 (.env.prod)

- `ENVIRONMENT`: 环境名称（dev/staging/prod）
- `POSTGRES_*`: PostgreSQL 数据库配置
- `REDIS_*`: Redis 配置
- `JWT_SECRET_KEY`: JWT 密钥（必须修改）
- `ENCRYPTION_KEY`: 加密密钥（32字符）
- `GITHUB_CLIENT_ID/SECRET`: GitHub OAuth 配置
- `GOOGLE_CLIENT_ID/SECRET`: Google OAuth 配置

### YAML 配置文件 (config.prod.yaml)

支持更详细的配置，包括：
- 服务器配置
- 数据库连接池
- 监控配置
- 日志配置

## 服务访问

- **前端**: https://yourdomain.com
- **API**: https://yourdomain.com/api/v1
- **API 文档**: https://yourdomain.com/api/docs
- **WebSocket**: wss://yourdomain.com/ws
- **监控指标**: https://yourdomain.com/metrics（仅内网）

## 监控和日志

### 查看日志

```bash
# 所有服务日志
docker-compose -f docker-compose.prod.yml logs -f

# 特定服务日志
docker-compose -f docker-compose.prod.yml logs -f api_gateway
docker-compose -f docker-compose.prod.yml logs -f nginx
```

### Prometheus 指标

访问 `/metrics` 端点获取 Prometheus 格式的指标数据。

### 健康检查

```bash
curl https://yourdomain.com/health
```

## Kubernetes 部署

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/postgres-sharded.yaml
kubectl apply -f k8s/kafka-nats.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/ingress.yaml
```

## Helm Chart

```bash
helm upgrade --install fastapi helm/fastapi \
  --namespace fastapi-platform \
  --create-namespace \
  --values helm/fastapi/values.yaml
```

常用参数：
| 目标 | 参数示例 |
| --- | --- |
| 切换事件总线 | `--set eventBus.type=kafka` |
| 配置 Kafka | `--set eventBus.kafka.brokers=kafka:9092` |
| 设置分片数 | `--set database.shards=4` |
| 启用粘性会话 | `--set ingress.sticky=true` |
| 自定义域名 | `--set ingress.host=api.example.com` |

## 数据库初始化

首次部署后，需要初始化数据库：

```bash
# 创建租户
curl -X POST "https://yourdomain.com/api/v1/tenants/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "默认租户",
    "code": "default",
    "description": "默认租户"
  }'

# 创建管理员用户和权限
# 参考 README_MULTI_TENANT.md
```

## 备份和恢复

### 数据库备份

```bash
# PostgreSQL 备份
docker-compose -f docker-compose.prod.yml exec postgres \
  pg_dump -U postgres fastapi_db > backup_$(date +%Y%m%d).sql

# Redis 备份
docker-compose -f docker-compose.prod.yml exec redis \
  redis-cli SAVE
```

### 数据恢复

```bash
# PostgreSQL 恢复
docker-compose -f docker-compose.prod.yml exec -T postgres \
  psql -U postgres fastapi_db < backup_20240101.sql
```

## 更新部署

```bash
# 拉取最新代码
git pull

# 重新构建和部署
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d

# 执行数据库迁移（如果有）
docker-compose -f docker-compose.prod.yml exec api_gateway \
  alembic upgrade head
```

## 故障排查

### 服务无法启动

1. 检查日志：`docker-compose logs <service_name>`
2. 检查端口占用：`netstat -tulpn | grep <port>`
3. 检查配置文件是否正确

### 数据库连接失败

1. 检查数据库服务是否运行
2. 检查连接配置是否正确
3. 检查网络连接

### SSL 证书问题

1. 确保证书文件存在且权限正确
2. 检查证书是否过期
3. 查看 Nginx 错误日志

## 安全建议

1. **修改默认密码**：所有服务的默认密码必须修改
2. **使用强密钥**：JWT_SECRET_KEY 和 ENCRYPTION_KEY 必须使用强随机字符串
3. **启用防火墙**：只开放必要端口（80, 443）
4. **定期更新**：保持 Docker 镜像和依赖包最新
5. **监控告警**：设置服务监控和告警
6. **备份策略**：定期备份数据库和重要数据

