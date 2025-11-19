"""
多租户支持 - Schema 隔离
"""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from app.core.config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class TenantContext:
    """租户上下文"""
    def __init__(self, tenant_id: int, schema_name: str):
        self.tenant_id = tenant_id
        self.schema_name = schema_name


class TenantManager:
    """租户管理器"""
    
    @staticmethod
    async def create_tenant_schema(session: AsyncSession, tenant_id: int, schema_name: str):
        """为租户创建独立的 Schema"""
        try:
            # 创建 Schema
            await session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))
            await session.commit()
            logger.info(f"创建租户 Schema: {schema_name} (租户ID: {tenant_id})")
        except Exception as e:
            await session.rollback()
            logger.error(f"创建租户 Schema 失败: {str(e)}")
            raise
    
    @staticmethod
    async def set_search_path(session: AsyncSession, schema_name: str):
        """设置当前会话的搜索路径到指定 Schema"""
        await session.execute(text(f"SET search_path TO {schema_name}, public"))
    
    @staticmethod
    async def get_tenant_schema_name(tenant_id: int) -> Optional[str]:
        """获取租户的 Schema 名称"""
        # 这里应该从数据库查询，简化处理
        return f"{settings.TENANT_SCHEMA_PREFIX}{tenant_id}"


def get_tenant_engine(tenant_id: int):
    """获取租户特定的数据库引擎"""
    # 可以通过连接参数设置默认 schema
    schema_name = f"{settings.TENANT_SCHEMA_PREFIX}{tenant_id}"
    return create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_size=20,
        max_overflow=40,
        pool_pre_ping=True,
        pool_recycle=3600,
        connect_args={
            "server_settings": {
                "search_path": f"{schema_name},public"
            }
        }
    )

