"""
中间件 - 租户隔离和权限检查
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from typing import Callable
from app.core.auth import decode_token
from app.core.tenant import TenantContext
from app.db.database import AsyncSessionLocal
from app.core.tenant import TenantManager
import logging

logger = logging.getLogger(__name__)


class TenantMiddleware(BaseHTTPMiddleware):
    """租户中间件 - 从请求中提取租户信息"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 从 Header 或 Token 中获取租户信息
        tenant_id = None
        
        # 从 Authorization Header 获取 Token
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                payload = decode_token(token)
                tenant_id = payload.get("tenant_id")
                request.state.user_id = str(payload.get("sub"))
                request.state.username = payload.get("username")
                request.state.roles = payload.get("roles", [])
                request.state.permissions = payload.get("permissions", [])
            except HTTPException:
                pass
        
        # 如果没有从 Token 获取，尝试从 Header 获取
        if not tenant_id:
            tenant_id = request.headers.get("X-Tenant-ID")
        
        if tenant_id:
            try:
                tenant_id = int(tenant_id)
                # 获取 Schema 名称
                schema_name = await TenantManager.get_tenant_schema_name(tenant_id)
                if schema_name:
                    request.state.tenant_context = TenantContext(tenant_id, schema_name)
            except (ValueError, TypeError):
                pass
        
        response = await call_next(request)
        return response


class PermissionMiddleware(BaseHTTPMiddleware):
    """权限检查中间件"""
    
    def __init__(self, app, required_permission: str = None):
        super().__init__(app)
        self.required_permission = required_permission
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 检查是否有租户上下文
        if not hasattr(request.state, "tenant_context"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="缺少租户信息"
            )
        
        # 检查权限
        if self.required_permission:
            permissions = getattr(request.state, "permissions", [])
            if self.required_permission not in permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"缺少权限: {self.required_permission}"
                )
        
        response = await call_next(request)
        return response


class AuditMiddleware(BaseHTTPMiddleware):
    """审计日志中间件"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 执行请求
        response = await call_next(request)
        
        # 记录审计日志
        if hasattr(request.state, "tenant_context"):
            try:
                async with AsyncSessionLocal() as session:
                    from app.db.models import AuditLog
                    from app.core.snowflake import snowflake
                    
                    audit_log = AuditLog(
                        id=snowflake.generate_id(),
                        tenant_id=request.state.tenant_context.tenant_id,
                        user_id=getattr(request.state, "user_id", None),
                        action=request.method,
                        resource=request.url.path,
                        ip_address=request.client.host if request.client else None,
                        user_agent=request.headers.get("user-agent"),
                        response_status=response.status_code,
                    )
                    session.add(audit_log)
                    await session.commit()
            except Exception as e:
                logger.error(f"记录审计日志失败: {str(e)}")
        
        return response

