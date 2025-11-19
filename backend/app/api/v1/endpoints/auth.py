"""
认证相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.db.database import get_db
from app.db.models import User, Tenant
from app.core.auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    create_token_payload,
    decode_token
)
from app.core.snowflake import snowflake
from app.core.dependencies import get_current_tenant, get_current_user_id
from app.core.tenant import TenantContext
from datetime import timedelta
from app.core.config import settings

router = APIRouter()


class LoginRequest(BaseModel):
    """登录请求"""
    username: str
    password: str
    tenant_id: Optional[int] = None


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    tenant_id: int
    username: str
    roles: list
    permissions: list


class RefreshTokenRequest(BaseModel):
    """刷新令牌请求"""
    refresh_token: str


@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """用户登录"""
    # 确定租户ID
    tenant_id = login_data.tenant_id or settings.DEFAULT_TENANT_ID
    
    # 查询用户（需要租户隔离）
    result = await db.execute(
        select(User).where(
            User.username == login_data.username,
            User.tenant_id == tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )
    
    # 获取用户角色和权限
    roles = [role.code for role in user.roles]
    permissions = []
    for role in user.roles:
        permissions.extend([perm.code for perm in role.permissions])
    permissions = list(set(permissions))  # 去重
    
    # 创建令牌
    token_data = create_token_payload(
        user_id=user.id,
        tenant_id=tenant_id,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,
        tenant_id=tenant_id,
        username=user.username,
        roles=roles,
        permissions=permissions
    )


@router.post("/refresh", response_model=LoginResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """刷新访问令牌"""
    try:
        payload = decode_token(refresh_data.refresh_token)
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌"
            )
        
        user_id = int(payload.get("sub"))
        tenant_id = payload.get("tenant_id")
        
        # 查询用户
        result = await db.execute(
            select(User).where(
                User.id == user_id,
                User.tenant_id == tenant_id
            )
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在或已被禁用"
            )
        
        # 获取用户角色和权限
        roles = [role.code for role in user.roles]
        permissions = []
        for role in user.roles:
            permissions.extend([perm.code for perm in role.permissions])
        permissions = list(set(permissions))
        
        # 创建新令牌
        token_data = create_token_payload(
            user_id=user.id,
            tenant_id=tenant_id,
            username=user.username,
            roles=roles,
            permissions=permissions
        )
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user_id=user.id,
            tenant_id=tenant_id,
            username=user.username,
            roles=roles,
            permissions=permissions
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="刷新令牌失败"
        )


@router.get("/me")
async def get_current_user_info(
    user_id: int = Depends(get_current_user_id),
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """获取当前用户信息"""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_context.tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    roles = [role.code for role in user.roles]
    permissions = []
    for role in user.roles:
        permissions.extend([perm.code for perm in role.permissions])
    permissions = list(set(permissions))
    
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "tenant_id": user.tenant_id,
        "roles": roles,
        "permissions": permissions,
        "is_active": user.is_active
    }

