# 扩展与弹性指南

本指南描述如何在业务量显著增长时，逐步升级事件总线、数据库、负载均衡以及部署方式。所有方案均与现有多租户 / RBAC 架构兼容。

## 1. 队列 / 广播升级

### 1.1 默认形态（Redis/Celery）
- 适合 < 5k 消息/秒、单集群
- Celery 负责任务调度，Redis 作为 Broker & Result Backend
- 主要 Topic：`task-created`, `task-status`, `websocket-broadcast`

### 1.2 切换到 Kafka
| 场景 | 建议配置 |
| --- | --- |
| 广播量级持续提升 (>50k msg/s) | 引入 Kafka 作为主总线 |
| 多数据中心 / 顺序一致性 | Kafka + Patroni PG 实例 |

```yaml
topics:
  - name: tenant.{tenant_id}.{channel}
    partitions: max(12, node_count * 2)
    replication_factor: 3
    retention.ms: 604800000  # 7 天
```

- Producer Key：`hash(tenant_id, channel)`
- Consumer Group：`{service-name}.{tenant_id}`
- 新增环境变量：
  - `EVENT_BUS_TYPE=kafka`
  - `KAFKA_BROKERS=kafka:9092`
  - `KAFKA_TOPIC_PREFIX=tenant`

### 1.3 切换到 NATS JetStream

适合轻量、低延迟、全局广播：

```bash
nats stream add TENANT_STREAM --subjects "TENANT.*.*" --storage file --replicas 3
```

环境变量：
- `EVENT_BUS_TYPE=nats`
- `NATS_URL=nats://nats:4222`
- `NATS_STREAM=TENANT_STREAM`

### 1.4 部署参考
- `docker-compose.streaming.yml`: 本地一键拉起 Kafka + NATS + UI
- `k8s/kafka-nats.yaml`: 生产集群 StatefulSet
- Helm 值：`helm/fastapi/values.yaml` 中 `eventBus` 段

## 2. 数据库分片与复制

### 2.1 分片原则
1. **租户优先**：默认每个租户独占 Schema，热租户迁移到独立实例
2. **主键哈希**：超大单租户 => `hash(id) % shard_count`
3. **分片数 ≥ 节点数 × 2**，提前预留伸缩空间

### 2.2 Shard Map

`settings.SHARD_MAP` 接收 JSON 字符串：
```json
{
  "tenant_1001": {
    "writer": "postgresql+asyncpg://pg-shard-a/tenant_1001",
    "readers": [
      "postgresql+asyncpg://pg-shard-a-ro1/tenant_1001",
      "postgresql+asyncpg://pg-shard-a-ro2/tenant_1001"
    ]
  }
}
```

### 2.3 读写分离
- `DEFAULT_DB_ROLE=writer`
- `get_db()` 根据 `execution_options(readonly=True)` 切换到读库
- 强一致读：通过 header `X-Read-Strong=true` 强制命中 writer

### 2.4 ClickHouse
- 使用 `ReplicatedMergeTree` + `Distributed` 表
- 分区键：`toYYYYMM(timestamp)` + `tenant_id`
- 通过 `ALTER TABLE ... MOVE PARTITION` 在线迁移

## 3. Nginx / LB 粘性策略

### 3.1 JWT 粘性
```nginx
map $http_authorization $jwt_hash {
  default $remote_addr;
  "~*Bearer (?P<token>.+)" $token;
}

upstream websocket_pool {
  sticky hash=$jwt_hash;
  server api_gateway-1:8000;
  server api_gateway-2:8000;
}

location /ws {
  proxy_pass http://websocket_pool;
  proxy_set_header Upgrade $http_upgrade;
  proxy_set_header Connection "upgrade";
}
```

### 3.2 云 LB (ALB / GCLB)
- AWS ALB：`stickiness.enabled=true` + Lambda@Edge 解析 JWT
- GKE Ingress：`sessionAffinityConfig.clientIP.timeoutSeconds=10800`

### 3.3 K8s Nginx Ingress
```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/affinity: cookie
    nginx.ingress.kubernetes.io/session-cookie-name: jwt-affinity
    nginx.ingress.kubernetes.io/session-cookie-hash: sha1
```

## 4. Kubernetes & Helm

### 4.1 示例清单
| 文件 | 描述 |
| --- | --- |
| `k8s/postgres-sharded.yaml` | StatefulSet + Service，示例 2-Shard PG |
| `k8s/kafka-nats.yaml` | Kafka（Strimzi 模式）+ NATS JetStream |
| `k8s/backend-deployment.yaml` | API Gateway + Celery，含 HPA 与 PodAntiAffinity |
| `k8s/ingress.yaml` | HTTPS + WebSocket + 粘性配置 |

部署：
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/postgres-sharded.yaml
kubectl apply -f k8s/kafka-nats.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/ingress.yaml
```

### 4.2 Helm Chart
目录：`helm/fastapi`

```bash
helm install fastapi helm/fastapi \
  --set image.tag=1.0.0 \
  --set eventBus.type=kafka \
  --set postgres.shards=4 \
  --values helm/fastapi/values-prod.yaml
```

关键 Values：
```yaml
eventBus:
  type: kafka
  kafka:
    brokers: "kafka:9092"
    topicPrefix: tenant
database:
  shardCount: 4
  replicaPerShard: 2
ingress:
  sticky: true
```

### 4.3 Compose 变体
- `docker-compose.prod.yml`: 标准生产
- `docker-compose.streaming.yml`: 启动 Kafka + NATS + Kafdrop
- `docker-compose.microservices.yml`: 拆分微服务（API / Worker / Beat）

## 5. 运维指标

| 指标 | Prometheus 名称 | 备注 |
| --- | --- | --- |
| HTTP QPS / 延迟 | `http_requests_total`, `http_request_duration_seconds` | 已内置 |
| Kafka Lag | `kafka_consumergroup_group_lag` | 通过 Kafka Exporter |
| Postgres 复制延迟 | `pg_replication_lag_seconds` | 使用 postgres_exporter |
| WebSocket 在线数 | `websocket_active_connections` | 已内置 |
| Celery 任务 | `celery_tasks_total` | 已内置 |

## 6. 迁移 Checklist
1. 初始化 Kafka / NATS，并在 `.env` 中切换 `EVENT_BUS_TYPE`
2. 部署分片 PG，更新 `SHARD_MAP`
3. 在 LB / Ingress 中开启粘性会话
4. 使用 `docker-compose.streaming.yml` 或 K8s/Helm 部署新组件
5. 通过 Prometheus / Grafana 验证流量、延迟与副本状态

