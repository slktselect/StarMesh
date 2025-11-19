"""
权限相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from pydantic import BaseModel
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Permission as PermissionModel
from app.core.snowflake import snowflake
from app.core.dependencies import get_current_tenant, get_tenant_db, require_permission
from app.core.tenant import TenantContext

router = APIRouter()


class PermissionCreate(BaseModel):
    """创建权限请求模型"""
    name: str
    code: str
    resource: str
    action: str
    description: str = ""


class PermissionResponse(BaseModel):
    """权限响应模型"""
    id: int
    tenant_id: int
    name: str
    code: str
    resource: str
    action: str
    description: str
    created_at: str
    
    class Config:
        from_attributes = True


@router.post("/", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    permission: PermissionCreate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("permission:create"))
):
    """创建权限"""
    # 检查权限代码是否已存在
    result = await db.execute(
        select(PermissionModel).where(
            PermissionModel.code == permission.code,
            PermissionModel.tenant_id == tenant_context.tenant_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="权限代码已存在"
        )
    
    permission_id = snowflake.generate_id()
    db_permission = PermissionModel(
        id=permission_id,
        tenant_id=tenant_context.tenant_id,
        name=permission.name,
        code=permission.code,
        resource=permission.resource,
        action=permission.action,
        description=permission.description
    )
    
    db.add(db_permission)
    await db.commit()
    await db.refresh(db_permission)
    
    return PermissionResponse(
        id=db_permission.id,
        tenant_id=db_permission.tenant_id,
        name=db_permission.name,
        code=db_permission.code,
        resource=db_permission.resource,
        action=db_permission.action,
        description=db_permission.description,
        created_at=db_permission.created_at.isoformat()
    )


@router.get("/", response_model=List[PermissionResponse])
async def get_permissions(
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("permission:read"))
):
    """获取权限列表"""
    result = await db.execute(
        select(PermissionModel).where(
            PermissionModel.tenant_id == tenant_context.tenant_id
        )
    )
    permissions = result.scalars().all()
    
    return [
        PermissionResponse(
            id=p.id,
            tenant_id=p.tenant_id,
            name=p.name,
            code=p.code,
            resource=p.resource,
            action=p.action,
            description=p.description,
            created_at=p.created_at.isoformat()
        )
        for p in permissions
    ]

