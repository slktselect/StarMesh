"""
角色相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Role as RoleModel, Permission, Menu
from app.core.snowflake import snowflake
from app.core.dependencies import get_current_tenant, get_tenant_db, require_permission
from app.core.tenant import TenantContext

router = APIRouter()


class RoleCreate(BaseModel):
    """创建角色请求模型"""
    name: str
    code: str
    description: str = ""
    permission_ids: Optional[List[int]] = []
    menu_ids: Optional[List[int]] = []


class RoleResponse(BaseModel):
    """角色响应模型"""
    id: int
    tenant_id: int
    name: str
    code: str
    description: str
    permissions: List[str]
    menus: List[str]
    created_at: str
    
    class Config:
        from_attributes = True


@router.post("/", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    role: RoleCreate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("role:create"))
):
    """创建角色"""
    # 检查角色代码是否已存在
    result = await db.execute(
        select(RoleModel).where(
            RoleModel.code == role.code,
            RoleModel.tenant_id == tenant_context.tenant_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="角色代码已存在"
        )
    
    role_id = snowflake.generate_id()
    db_role = RoleModel(
        id=role_id,
        tenant_id=tenant_context.tenant_id,
        name=role.name,
        code=role.code,
        description=role.description
    )
    
    # 分配权限
    if role.permission_ids:
        result = await db.execute(
            select(Permission).where(
                Permission.id.in_(role.permission_ids),
                Permission.tenant_id == tenant_context.tenant_id
            )
        )
        db_role.permissions = list(result.scalars().all())
    
    # 分配菜单
    if role.menu_ids:
        result = await db.execute(
            select(Menu).where(
                Menu.id.in_(role.menu_ids),
                Menu.tenant_id == tenant_context.tenant_id
            )
        )
        db_role.menus = list(result.scalars().all())
    
    db.add(db_role)
    await db.commit()
    await db.refresh(db_role)
    
    return RoleResponse(
        id=db_role.id,
        tenant_id=db_role.tenant_id,
        name=db_role.name,
        code=db_role.code,
        description=db_role.description,
        permissions=[p.code for p in db_role.permissions],
        menus=[m.name for m in db_role.menus],
        created_at=db_role.created_at.isoformat()
    )


@router.get("/", response_model=List[RoleResponse])
async def get_roles(
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("role:read"))
):
    """获取角色列表"""
    result = await db.execute(
        select(RoleModel).where(RoleModel.tenant_id == tenant_context.tenant_id)
    )
    roles = result.scalars().all()
    
    return [
        RoleResponse(
            id=r.id,
            tenant_id=r.tenant_id,
            name=r.name,
            code=r.code,
            description=r.description,
            permissions=[p.code for p in r.permissions],
            menus=[m.name for m in r.menus],
            created_at=r.created_at.isoformat()
        )
        for r in roles
    ]


@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("role:read"))
):
    """获取单个角色"""
    result = await db.execute(
        select(RoleModel).where(
            RoleModel.id == role_id,
            RoleModel.tenant_id == tenant_context.tenant_id
        )
    )
    role = result.scalar_one_or_none()
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="角色不存在"
        )
    
    return RoleResponse(
        id=role.id,
        tenant_id=role.tenant_id,
        name=role.name,
        code=role.code,
        description=role.description,
        permissions=[p.code for p in role.permissions],
        menus=[m.name for m in role.menus],
        created_at=role.created_at.isoformat()
    )

