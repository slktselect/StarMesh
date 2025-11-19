"""
API 路由汇总
"""
from fastapi import APIRouter
from app.api.v1.endpoints import users, tasks, auth, tenants, roles, permissions, oauth, websocket, captcha, files

api_router = APIRouter()

# 注册各个模块的路由
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(oauth.router, prefix="/auth/oauth", tags=["OAuth"])
api_router.include_router(captcha.router, prefix="/captcha", tags=["验证码"])
api_router.include_router(websocket.router, prefix="", tags=["WebSocket"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["租户"])
api_router.include_router(users.router, prefix="/users", tags=["用户"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["任务"])
api_router.include_router(roles.router, prefix="/roles", tags=["角色"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["权限"])
api_router.include_router(files.router, prefix="/files", tags=["文件"])

