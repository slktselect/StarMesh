-- ClickHouse 初始化脚本

-- 创建数据库
CREATE DATABASE IF NOT EXISTS analytics;

USE analytics;

-- 创建分析事件表
CREATE TABLE IF NOT EXISTS analytics_events
(
    id UInt64,
    event_type String,
    user_id UInt64,
    timestamp DateTime,
    properties String
)
ENGINE = MergeTree()
ORDER BY (timestamp, id)
PARTITION BY toYYYYMM(timestamp);

-- 创建用户行为聚合表
CREATE TABLE IF NOT EXISTS user_behavior_agg
(
    date Date,
    user_id UInt64,
    event_count UInt32,
    event_types Array(String)
)
ENGINE = SummingMergeTree()
ORDER BY (date, user_id);

