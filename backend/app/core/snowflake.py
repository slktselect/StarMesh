"""
雪花算法 ID 生成器
支持分布式部署，确保唯一性
"""
import time
import threading
from typing import Optional
from app.core.config import settings


class SnowflakeGenerator:
    """雪花算法 ID 生成器"""
    
    # 时间戳、数据中心ID、机器ID、序列号的位数
    TIMESTAMP_BITS = 41
    DATACENTER_ID_BITS = 5
    WORKER_ID_BITS = 5
    SEQUENCE_BITS = 12
    
    # 最大值
    MAX_DATACENTER_ID = (1 << DATACENTER_ID_BITS) - 1
    MAX_WORKER_ID = (1 << WORKER_ID_BITS) - 1
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1
    
    # 位移
    WORKER_ID_SHIFT = SEQUENCE_BITS
    DATACENTER_ID_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS
    TIMESTAMP_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS + DATACENTER_ID_BITS
    
    # 起始时间戳 (2024-01-01 00:00:00)
    EPOCH = 1704067200000
    
    def __init__(self, worker_id: int = None, datacenter_id: int = None):
        """
        初始化雪花算法生成器
        
        Args:
            worker_id: 机器ID (0-31)
            datacenter_id: 数据中心ID (0-31)
        """
        self.worker_id = worker_id or settings.SNOWFLAKE_WORKER_ID
        self.datacenter_id = datacenter_id or settings.SNOWFLAKE_DATACENTER_ID
        
        if self.worker_id > self.MAX_WORKER_ID or self.worker_id < 0:
            raise ValueError(f"worker_id must be between 0 and {self.MAX_WORKER_ID}")
        
        if self.datacenter_id > self.MAX_DATACENTER_ID or self.datacenter_id < 0:
            raise ValueError(f"datacenter_id must be between 0 and {self.MAX_DATACENTER_ID}")
        
        self.sequence = 0
        self.last_timestamp = -1
        self.lock = threading.Lock()
    
    def _current_timestamp(self) -> int:
        """获取当前时间戳（毫秒）"""
        return int(time.time() * 1000)
    
    def _wait_next_millis(self, last_timestamp: int) -> int:
        """等待下一毫秒"""
        timestamp = self._current_timestamp()
        while timestamp <= last_timestamp:
            timestamp = self._current_timestamp()
        return timestamp
    
    def generate_id(self) -> int:
        """
        生成唯一ID
        
        Returns:
            64位整数ID
        """
        with self.lock:
            timestamp = self._current_timestamp()
            
            # 时钟回拨处理
            if timestamp < self.last_timestamp:
                raise RuntimeError(
                    f"Clock moved backwards. Refusing to generate id for "
                    f"{self.last_timestamp - timestamp} milliseconds"
                )
            
            # 同一毫秒内
            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
                # 序列号溢出，等待下一毫秒
                if self.sequence == 0:
                    timestamp = self._wait_next_millis(self.last_timestamp)
            else:
                self.sequence = 0
            
            self.last_timestamp = timestamp
            
            # 生成ID
            return (
                ((timestamp - self.EPOCH) << self.TIMESTAMP_SHIFT) |
                (self.datacenter_id << self.DATACENTER_ID_SHIFT) |
                (self.worker_id << self.WORKER_ID_SHIFT) |
                self.sequence
            )
    
    def parse_id(self, snowflake_id: int) -> dict:
        """
        解析雪花算法ID
        
        Args:
            snowflake_id: 雪花算法ID
            
        Returns:
            包含时间戳、数据中心ID、机器ID、序列号的字典
        """
        timestamp = (snowflake_id >> self.TIMESTAMP_SHIFT) + self.EPOCH
        datacenter_id = (snowflake_id >> self.DATACENTER_ID_SHIFT) & self.MAX_DATACENTER_ID
        worker_id = (snowflake_id >> self.WORKER_ID_SHIFT) & self.MAX_WORKER_ID
        sequence = snowflake_id & self.MAX_SEQUENCE
        
        return {
            "timestamp": timestamp,
            "datacenter_id": datacenter_id,
            "worker_id": worker_id,
            "sequence": sequence
        }


# 全局实例
snowflake = SnowflakeGenerator()

