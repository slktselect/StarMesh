"""
租户相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from pydantic import BaseModel
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Tenant as TenantModel
from app.core.snowflake import snowflake
from app.core.tenant import TenantManager
from app.core.config import settings

router = APIRouter()


class TenantCreate(BaseModel):
    """创建租户请求模型"""
    name: str
    code: str
    description: str = ""


class TenantResponse(BaseModel):
    """租户响应模型"""
    id: int
    name: str
    code: str
    schema_name: str
    status: str
    description: str
    created_at: str
    
    class Config:
        from_attributes = True


@router.post("/", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(tenant: TenantCreate, db: AsyncSession = Depends(get_db)):
    """创建租户（系统管理员功能）"""
    # 检查租户代码是否已存在
    result = await db.execute(
        select(TenantModel).where(TenantModel.code == tenant.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="租户代码已存在"
        )
    
    tenant_id = snowflake.generate_id()
    schema_name = f"{settings.TENANT_SCHEMA_PREFIX}{tenant_id}"
    
    db_tenant = TenantModel(
        id=tenant_id,
        name=tenant.name,
        code=tenant.code,
        schema_name=schema_name,
        description=tenant.description,
        status="active"
    )
    
    db.add(db_tenant)
    await db.commit()
    
    # 创建租户 Schema
    await TenantManager.create_tenant_schema(db, tenant_id, schema_name)
    
    await db.refresh(db_tenant)
    
    return TenantResponse(
        id=db_tenant.id,
        name=db_tenant.name,
        code=db_tenant.code,
        schema_name=db_tenant.schema_name,
        status=db_tenant.status,
        description=db_tenant.description,
        created_at=db_tenant.created_at.isoformat()
    )


@router.get("/", response_model=List[TenantResponse])
async def get_tenants(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """获取租户列表"""
    result = await db.execute(
        select(TenantModel).offset(skip).limit(limit)
    )
    tenants = result.scalars().all()
    
    return [
        TenantResponse(
            id=t.id,
            name=t.name,
            code=t.code,
            schema_name=t.schema_name,
            status=t.status,
            description=t.description,
            created_at=t.created_at.isoformat()
        )
        for t in tenants
    ]


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(tenant_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个租户"""
    result = await db.execute(
        select(TenantModel).where(TenantModel.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="租户不存在"
        )
    
    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        code=tenant.code,
        schema_name=tenant.schema_name,
        status=tenant.status,
        description=tenant.description,
        created_at=tenant.created_at.isoformat()
    )

