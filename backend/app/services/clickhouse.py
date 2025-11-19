"""
ClickHouse 服务
"""
from clickhouse_driver import Client
from app.core.config import settings
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class ClickHouseService:
    """ClickHouse 服务类"""
    
    def __init__(self):
        self.client = Client(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
            database=settings.CLICKHOUSE_DB,
            user=settings.CLICKHOUSE_USER,
            password=settings.CLICKHOUSE_PASSWORD,
        )
    
    def execute_query(self, query: str, params: Dict[str, Any] = None) -> List:
        """执行查询"""
        try:
            if params:
                return self.client.execute(query, params)
            return self.client.execute(query)
        except Exception as e:
            logger.error(f"ClickHouse 查询失败: {str(e)}")
            raise
    
    def insert_data(self, table: str, data: List[Dict[str, Any]]):
        """插入数据"""
        try:
            if not data:
                return
            
            # 构建插入语句
            columns = list(data[0].keys())
            placeholders = ", ".join(columns)
            
            query = f"INSERT INTO {table} ({placeholders}) VALUES"
            self.client.execute(query, data)
            
            logger.info(f"成功插入 {len(data)} 条数据到 {table}")
        except Exception as e:
            logger.error(f"ClickHouse 插入失败: {str(e)}")
            raise
    
    def create_table_if_not_exists(self, table_name: str, schema: str):
        """创建表（如果不存在）"""
        try:
            query = f"CREATE TABLE IF NOT EXISTS {table_name} {schema} ENGINE = MergeTree() ORDER BY id"
            self.client.execute(query)
            logger.info(f"表 {table_name} 创建成功或已存在")
        except Exception as e:
            logger.error(f"创建表失败: {str(e)}")
            raise


# 全局实例
clickhouse_service = ClickHouseService()

