"""
FastAPI 主应用入口
支持高并发、多租户、微服务架构
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config_loader import load_settings
from app.api.v1.router import api_router
from app.db.database import init_db
from app.core.logging import setup_logging
from app.core.middleware import TenantMiddleware, AuditMiddleware
from app.core.monitoring import metrics_endpoint, MonitoringMiddleware
from app.core.ws_broker import broker

# 导入 gRPC 服务（如果存在）
try:
    from app.grpc_services import start_grpc_server, stop_grpc_server
    GRPC_ENABLED = True
except ImportError:
    GRPC_ENABLED = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    setup_logging()
    await init_db()
    
    await broker.start()
    
    # 启动 gRPC 服务
    if GRPC_ENABLED:
        await start_grpc_server()
    
    yield
    
    # 关闭时清理
    if GRPC_ENABLED:
        await stop_grpc_server()
    await broker.stop()


# 加载配置（支持多环境）
settings = load_settings()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="高并发 FastAPI 项目 - 多租户、RBAC、微服务架构",
    lifespan=lifespan,
)

# 添加监控中间件
if settings.PROMETHEUS_ENABLED:
    app.add_middleware(MonitoringMiddleware)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加租户中间件
app.add_middleware(TenantMiddleware)

# 添加审计日志中间件
app.add_middleware(AuditMiddleware)

# 注册路由
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
async def root():
    """健康检查"""
    return {
        "message": "FastAPI 高并发服务 - 多租户架构",
        "version": settings.VERSION,
        "status": "running",
        "features": ["multi-tenant", "rbac", "microservices", "grpc"]
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy"}


@app.get("/metrics")
async def metrics():
    """Prometheus 指标端点"""
    if settings.PROMETHEUS_ENABLED:
        return metrics_endpoint()
    return {"status": "disabled"}
