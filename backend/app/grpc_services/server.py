import asyncio
import grpc
from concurrent import futures
from app.core.config import settings
import logging
import os
import httpx

logger = logging.getLogger(__name__)

_server = None


async def start_grpc_server():
    """启动 gRPC 服务器"""
    global _server
    
    try:
        # 这里应该导入并注册实际的 gRPC 服务
        # 示例：from app.grpc_services.auth_service import AuthServiceServicer
        
        _server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))
        
        # 添加服务
        # auth_pb2_grpc.add_AuthServiceServicer_to_server(
        #     AuthServiceServicer(), _server
        # )
        
        listen_addr = f'[::]:{settings.GRPC_PORT}'
        _server.add_insecure_port(listen_addr)
        
        await _server.start()
        logger.info(f"gRPC 服务器已启动，监听端口: {settings.GRPC_PORT}")
        await _register_service()
        
        # 在后台运行
        asyncio.create_task(_wait_for_termination())
        
    except Exception as e:
        logger.error(f"启动 gRPC 服务器失败: {str(e)}")
        raise


async def _wait_for_termination():
    """等待服务器终止"""
    global _server
    if _server:
        await _server.wait_for_termination()


async def stop_grpc_server():
    """停止 gRPC 服务器"""
    global _server
    if _server:
        await _server.stop(grace=5)
        logger.info("gRPC 服务器已停止")
    await _deregister_service()


async def _register_service():
    name = os.getenv("SERVICE_NAME") or "api_gateway"
    provider = settings.REGISTRY_PROVIDER or "none"
    if provider != "consul":
        return
    host = settings.CONSUL_HOST or "localhost"
    port = settings.CONSUL_PORT or 8500
    base = f"http://{host}:{port}"
    payload = {
        "Name": name,
        "Address": os.getenv("POD_IP") or os.getenv("HOST_IP") or "",
        "Port": settings.GRPC_PORT,
        "Check": {
            "GRPC": f"{os.getenv('POD_IP') or os.getenv('HOST_IP') or '127.0.0.1'}:{settings.GRPC_PORT}",
            "Interval": "10s"
        }
    }
    async with httpx.AsyncClient(timeout=5) as client:
        await client.put(f"{base}/v1/agent/service/register", json=payload)

async def _deregister_service():
    name = os.getenv("SERVICE_NAME") or "api_gateway"
    provider = settings.REGISTRY_PROVIDER or "none"
    if provider != "consul":
        return
    host = settings.CONSUL_HOST or "localhost"
    port = settings.CONSUL_PORT or 8500
    base = f"http://{host}:{port}"
    async with httpx.AsyncClient(timeout=5) as client:
        await client.put(f"{base}/v1/agent/service/deregister/{name}")

