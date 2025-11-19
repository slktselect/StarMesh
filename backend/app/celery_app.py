"""
Celery 应用配置
支持异步任务和定时任务
"""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

# 创建 Celery 实例
celery_app = Celery(
    "fastapi_celery",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks"]
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟
    task_soft_time_limit=25 * 60,  # 25分钟
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
)

# 定时任务配置
celery_app.conf.beat_schedule = {
    "sync-to-clickhouse": {
        "task": "app.tasks.clickhouse_sync.sync_data_to_clickhouse",
        "schedule": crontab(minute="*/5"),  # 每5分钟执行一次
    },
    "cleanup-old-tasks": {
        "task": "app.tasks.cleanup.cleanup_old_tasks",
        "schedule": crontab(hour=2, minute=0),  # 每天凌晨2点执行
    },
}

