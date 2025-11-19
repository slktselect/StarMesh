"""
应用配置管理
"""
from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    """应用配置"""
    
    # 项目信息
    PROJECT_NAME: str = "FastAPI High Concurrency Project"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # CORS 配置
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # PostgreSQL 配置
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "fastapi_db"
    DATABASE_URL: Optional[str] = None
    
    @property
    def DATABASE_URL(self) -> str:
        if self.__dict__.get("DATABASE_URL"):
            return self.__dict__["DATABASE_URL"]
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    # Redis 配置
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    
    @property
    def REDIS_URL(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    # Celery 配置
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"
    
    # ClickHouse 配置
    CLICKHOUSE_HOST: str = "clickhouse"
    CLICKHOUSE_PORT: int = 9000
    CLICKHOUSE_DB: str = "analytics"
    CLICKHOUSE_USER: str = "default"
    CLICKHOUSE_PASSWORD: str = ""
    
    # 雪花算法配置
    SNOWFLAKE_WORKER_ID: int = 1
    SNOWFLAKE_DATACENTER_ID: int = 1
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # JWT 配置
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # 多租户配置
    TENANT_SCHEMA_PREFIX: str = "tenant_"
    DEFAULT_TENANT_ID: int = 1
    
    # gRPC 配置
    GRPC_PORT: int = 50051
    USER_SERVICE_GRPC_URL: str = "user-service:50051"
    TASK_SERVICE_GRPC_URL: str = "task-service:50051"
    AUTH_SERVICE_GRPC_URL: str = "auth-service:50051"
    
    # OAuth 配置
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/oauth/callback"
    
    # 加密配置
    ENCRYPTION_KEY: str = "your-encryption-key-32-chars-long!!"  # 32 字符密钥
    
    # 验证码配置
    CAPTCHA_EXPIRE_SECONDS: int = 300  # 5分钟
    SMS_PROVIDER: Optional[str] = None  # aliyun, tencent, etc.
    SMS_ACCESS_KEY: Optional[str] = None
    SMS_SECRET_KEY: Optional[str] = None
    SMS_SIGN_NAME: Optional[str] = None
    SMS_TEMPLATE_CODE: Optional[str] = None
    
    # WebSocket 配置
    WEBSOCKET_PATH: str = "/ws"
    WEBSOCKET_MAX_CONNECTIONS: int = 1000
    
    # 事件总线配置
    EVENT_BUS_TYPE: str = "redis"  # redis | kafka | nats
    KAFKA_BROKERS: str = "kafka:9092"
    KAFKA_CLIENT_ID: str = "fastapi-gateway"
    KAFKA_TOPIC_PREFIX: str = "tenant"
    NATS_URL: str = "nats://nats:4222"
    NATS_STREAM: str = "TENANT_STREAM"
    NATS_DURABLE: str = "fastapi-durable"
    
    # HTTPS/TLS 配置
    SSL_CERT_PATH: Optional[str] = None
    SSL_KEY_PATH: Optional[str] = None
    ENABLE_HTTPS: bool = False
    
    # 监控配置
    PROMETHEUS_ENABLED: bool = True
    PROMETHEUS_PORT: int = 9090
    
    # 环境配置
    ENVIRONMENT: str = "dev"  # dev, staging, prod

    # CDN/静态资源
    STATIC_CDN_BASE: Optional[str] = None

    # 去中心化存储
    STORAGE_BACKEND: str = "ipfs"
    IPFS_API_URL: Optional[str] = None
    IPFS_GATEWAY_BASE: Optional[str] = "https://ipfs.io/ipfs"
    IPFS_API_TOKEN: Optional[str] = None
    WEB3_STORAGE_TOKEN: Optional[str] = None

    REGISTRY_PROVIDER: Optional[str] = None
    CONSUL_HOST: Optional[str] = None
    CONSUL_PORT: Optional[int] = None

    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    DB_POOL_RECYCLE: int = 3600

    BROKER_TYPE: str = "redis"
    
    # 数据库分片配置
    SHARDING_ENABLED: bool = False
    SHARD_MAP: Optional[str] = None  # JSON 字符串: {"tenant_1":{"writer":"postgresql://...","readers":["..."]}}
    DEFAULT_DB_ROLE: str = "writer"  # writer / reader
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

