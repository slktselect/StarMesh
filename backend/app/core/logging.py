"""
日志配置
"""
import logging
import sys
from app.core.config import settings


def setup_logging():
    """设置日志配置"""
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format=settings.LOG_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

