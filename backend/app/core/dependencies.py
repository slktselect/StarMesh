"""
依赖注入 - 获取当前用户和租户信息
"""
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.core.tenant import TenantContext, TenantManager
from typing import Optional


async def get_current_tenant(request: Request) -> TenantContext:
    """获取当前租户上下文"""
    if not hasattr(request.state, "tenant_context"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="缺少租户信息"
        )
    return request.state.tenant_context


async def get_current_user_id(request: Request) -> int:
    """获取当前用户ID"""
    if not hasattr(request.state, "user_id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未认证"
        )
    return int(request.state.user_id)


async def get_current_permissions(request: Request) -> list:
    """获取当前用户权限"""
    return getattr(request.state, "permissions", [])


async def get_tenant_db(
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
) -> AsyncSession:
    """获取租户特定的数据库会话"""
    # 设置搜索路径到租户 Schema
    await TenantManager.set_search_path(db, tenant_context.schema_name)
    return db


def require_permission(permission_code: str):
    """权限检查装饰器"""
    async def permission_checker(
        permissions: list = Depends(get_current_permissions)
    ):
        if permission_code not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"缺少权限: {permission_code}"
            )
        return True
    
    return permission_checker

