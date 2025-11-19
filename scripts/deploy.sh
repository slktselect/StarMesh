#!/bin/bash
# 一键部署脚本

set -e

echo "开始部署 FastAPI 多租户项目..."

# 检查环境变量文件
if [ ! -f .env.prod ]; then
    echo "错误: 未找到 .env.prod 文件"
    echo "请复制 .env.example 为 .env.prod 并配置相关参数"
    exit 1
fi

# 加载环境变量
export $(cat .env.prod | grep -v '^#' | xargs)

# 创建必要的目录
mkdir -p logs
mkdir -p nginx/ssl
mkdir -p nginx/logs
mkdir -p nginx/certbot

# 检查 SSL 证书
if [ ! -f nginx/ssl/cert.pem ] || [ ! -f nginx/ssl/key.pem ]; then
    echo "警告: 未找到 SSL 证书文件"
    echo "请将证书文件放置到 nginx/ssl/ 目录"
    echo "或使用 Let's Encrypt 生成证书"
fi

# 构建镜像
echo "构建 Docker 镜像..."
docker-compose -f docker-compose.prod.yml build

# 启动服务
echo "启动服务..."
docker-compose -f docker-compose.prod.yml up -d

# 等待服务就绪
echo "等待服务启动..."
sleep 10

# 检查服务状态
echo "检查服务状态..."
docker-compose -f docker-compose.prod.yml ps

# 初始化数据库
echo "初始化数据库..."
docker-compose -f docker-compose.prod.yml exec -T api_gateway python -c "
from app.db.database import init_db
import asyncio
asyncio.run(init_db())
print('数据库初始化完成')
"

echo "部署完成！"
echo "访问地址:"
echo "  - HTTP: http://localhost"
echo "  - HTTPS: https://localhost"
echo "  - API 文档: https://localhost/api/docs"

