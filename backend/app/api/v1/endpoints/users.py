"""
用户相关 API - 支持多租户和权限控制
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import User as UserModel, Role
from app.core.snowflake import snowflake
from app.core.dependencies import (
    get_current_tenant,
    get_current_user_id,
    get_tenant_db,
    require_permission
)
from app.core.tenant import TenantContext
from app.core.auth import get_password_hash

router = APIRouter()


class UserCreate(BaseModel):
    """创建用户请求模型"""
    username: str
    email: EmailStr
    password: str
    role_ids: Optional[List[int]] = []


class UserUpdate(BaseModel):
    """更新用户请求模型"""
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    role_ids: Optional[List[int]] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    """用户响应模型"""
    id: int
    tenant_id: int
    username: str
    email: str
    is_active: bool
    roles: List[str]
    created_at: str
    
    class Config:
        from_attributes = True


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("user:create"))
):
    """创建用户（需要 user:create 权限）"""
    # 检查用户名是否已存在（同一租户内）
    result = await db.execute(
        select(UserModel).where(
            UserModel.username == user.username,
            UserModel.tenant_id == tenant_context.tenant_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 检查邮箱是否已存在（同一租户内）
    result = await db.execute(
        select(UserModel).where(
            UserModel.email == user.email,
            UserModel.tenant_id == tenant_context.tenant_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已存在"
        )
    
    # 生成唯一ID
    user_id = snowflake.generate_id()
    
    # 创建用户
    db_user = UserModel(
        id=user_id,
        tenant_id=tenant_context.tenant_id,
        username=user.username,
        email=user.email,
        password_hash=get_password_hash(user.password)
    )
    
    # 分配角色
    if user.role_ids:
        result = await db.execute(
            select(Role).where(
                Role.id.in_(user.role_ids),
                Role.tenant_id == tenant_context.tenant_id
            )
        )
        roles = result.scalars().all()
        db_user.roles = list(roles)
    
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    
    return UserResponse(
        id=db_user.id,
        tenant_id=db_user.tenant_id,
        username=db_user.username,
        email=db_user.email,
        is_active=db_user.is_active,
        roles=[role.code for role in db_user.roles],
        created_at=db_user.created_at.isoformat()
    )


@router.get("/", response_model=List[UserResponse])
async def get_users(
    skip: int = 0,
    limit: int = 100,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("user:read"))
):
    """获取用户列表（需要 user:read 权限）"""
    result = await db.execute(
        select(UserModel)
        .where(UserModel.tenant_id == tenant_context.tenant_id)
        .offset(skip)
        .limit(limit)
    )
    users = result.scalars().all()
    
    return [
        UserResponse(
            id=user.id,
            tenant_id=user.tenant_id,
            username=user.username,
            email=user.email,
            is_active=user.is_active,
            roles=[role.code for role in user.roles],
            created_at=user.created_at.isoformat()
        )
        for user in users
    ]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("user:read"))
):
    """获取单个用户（需要 user:read 权限）"""
    result = await db.execute(
        select(UserModel).where(
            UserModel.id == user_id,
            UserModel.tenant_id == tenant_context.tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return UserResponse(
        id=user.id,
        tenant_id=user.tenant_id,
        username=user.username,
        email=user.email,
        is_active=user.is_active,
        roles=[role.code for role in user.roles],
        created_at=user.created_at.isoformat()
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("user:update"))
):
    """更新用户（需要 user:update 权限）"""
    result = await db.execute(
        select(UserModel).where(
            UserModel.id == user_id,
            UserModel.tenant_id == tenant_context.tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 更新字段
    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    
    # 更新角色
    if user_update.role_ids is not None:
        result = await db.execute(
            select(Role).where(
                Role.id.in_(user_update.role_ids),
                Role.tenant_id == tenant_context.tenant_id
            )
        )
        user.roles = list(result.scalars().all())
    
    await db.commit()
    await db.refresh(user)
    
    return UserResponse(
        id=user.id,
        tenant_id=user.tenant_id,
        username=user.username,
        email=user.email,
        is_active=user.is_active,
        roles=[role.code for role in user.roles],
        created_at=user.created_at.isoformat()
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    tenant_context: TenantContext = Depends(get_current_tenant),
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("user:delete"))
):
    """删除用户（需要 user:delete 权限）"""
    # 不能删除自己
    if user_id == current_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己"
        )
    
    result = await db.execute(
        select(UserModel).where(
            UserModel.id == user_id,
            UserModel.tenant_id == tenant_context.tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    await db.delete(user)
    await db.commit()
    
    return
