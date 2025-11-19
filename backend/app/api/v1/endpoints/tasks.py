"""
任务相关 API - 支持多租户和权限控制
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Task as TaskModel
from app.core.snowflake import snowflake
from app.core.dependencies import (
    get_current_tenant,
    get_current_user_id,
    get_tenant_db,
    require_permission
)
from app.core.tenant import TenantContext

router = APIRouter()


class TaskCreate(BaseModel):
    """创建任务请求模型"""
    name: str
    description: str = ""
    priority: int = 0


class TaskUpdate(BaseModel):
    """更新任务请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[int] = None


class TaskResponse(BaseModel):
    """任务响应模型"""
    id: int
    tenant_id: int
    user_id: int
    name: str
    description: str
    status: str
    priority: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task: TaskCreate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("task:create"))
):
    """创建任务（需要 task:create 权限）"""
    task_id = snowflake.generate_id()
    
    db_task = TaskModel(
        id=task_id,
        tenant_id=tenant_context.tenant_id,
        user_id=current_user_id,
        name=task.name,
        description=task.description,
        priority=task.priority,
        status="pending"
    )
    
    db.add(db_task)
    await db.commit()
    await db.refresh(db_task)
    
    return db_task


@router.get("/", response_model=List[TaskResponse])
async def get_tasks(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("task:read"))
):
    """获取任务列表（需要 task:read 权限）"""
    query = select(TaskModel).where(
        TaskModel.tenant_id == tenant_context.tenant_id
    )
    
    if status_filter:
        query = query.where(TaskModel.status == status_filter)
    
    result = await db.execute(query.offset(skip).limit(limit))
    tasks = result.scalars().all()
    return tasks


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("task:read"))
):
    """获取单个任务（需要 task:read 权限）"""
    result = await db.execute(
        select(TaskModel).where(
            TaskModel.id == task_id,
            TaskModel.tenant_id == tenant_context.tenant_id
        )
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_update: TaskUpdate,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("task:update"))
):
    """更新任务（需要 task:update 权限）"""
    result = await db.execute(
        select(TaskModel).where(
            TaskModel.id == task_id,
            TaskModel.tenant_id == tenant_context.tenant_id
        )
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    # 更新字段
    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    
    await db.commit()
    await db.refresh(task)
    
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    tenant_context: TenantContext = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_tenant_db),
    _: bool = Depends(require_permission("task:delete"))
):
    """删除任务（需要 task:delete 权限）"""
    result = await db.execute(
        select(TaskModel).where(
            TaskModel.id == task_id,
            TaskModel.tenant_id == tenant_context.tenant_id
        )
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    await db.delete(task)
    await db.commit()
    
    return
