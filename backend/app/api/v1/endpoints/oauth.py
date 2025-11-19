"""
OAuth 登录（GitHub/Google）
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import httpx
from authlib.integrations.starlette_client import OAuth

from app.db.database import get_db
from app.db.models import User as UserModel, Tenant
from app.core.snowflake import snowflake
from app.core.auth import (
    create_access_token,
    create_refresh_token,
    create_token_payload,
    get_password_hash
)
from app.core.config import settings
from app.core.dependencies import get_current_tenant
from app.core.tenant import TenantContext

router = APIRouter()

# OAuth 客户端
oauth = OAuth()

# 注册 OAuth 提供商
if settings.GITHUB_CLIENT_ID and settings.GITHUB_CLIENT_SECRET:
    oauth.register(
        name='github',
        client_id=settings.GITHUB_CLIENT_ID,
        client_secret=settings.GITHUB_CLIENT_SECRET,
        server_metadata_url='https://github.com/login/oauth/authorize',
        client_kwargs={
            'scope': 'user:email'
        }
    )

if settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET:
    oauth.register(
        name='google',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={
            'scope': 'openid email profile'
        }
    )


@router.get("/github")
async def github_login(request: Request, tenant_id: Optional[int] = None):
    """GitHub OAuth 登录"""
    if not settings.GITHUB_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth 未配置"
        )
    
    redirect_uri = f"{settings.OAUTH_REDIRECT_URI}?provider=github&tenant_id={tenant_id or settings.DEFAULT_TENANT_ID}"
    
    return await oauth.github.authorize_redirect(request, redirect_uri)


@router.get("/google")
async def google_login(request: Request, tenant_id: Optional[int] = None):
    """Google OAuth 登录"""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth 未配置"
        )
    
    redirect_uri = f"{settings.OAUTH_REDIRECT_URI}?provider=google&tenant_id={tenant_id or settings.DEFAULT_TENANT_ID}"
    
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/callback")
async def oauth_callback(
    request: Request,
    provider: str,
    tenant_id: int,
    db: AsyncSession = Depends(get_db)
):
    """OAuth 回调处理"""
    if provider == "github":
        token = await oauth.github.authorize_access_token(request)
        async with httpx.AsyncClient() as client:
            # 获取用户信息
            resp = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": f"Bearer {token['access_token']}"}
            )
            user_info = resp.json()
            
            # 获取邮箱
            email_resp = await client.get(
                "https://api.github.com/user/emails",
                headers={"Authorization": f"Bearer {token['access_token']}"}
            )
            emails = email_resp.json()
            email = next((e['email'] for e in emails if e['primary']), None)
            
            username = user_info.get('login')
            oauth_id = str(user_info.get('id'))
    
    elif provider == "google":
        token = await oauth.google.authorize_access_token(request)
        user_info = token.get('userinfo')
        
        username = user_info.get('email', '').split('@')[0]
        email = user_info.get('email')
        oauth_id = user_info.get('sub')
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不支持的 OAuth 提供商"
        )
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无法获取用户邮箱"
        )
    
    # 查询或创建用户
    result = await db.execute(
        select(UserModel).where(
            UserModel.email == email,
            UserModel.tenant_id == tenant_id
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        # 创建新用户
        user_id = snowflake.generate_id()
        user = UserModel(
            id=user_id,
            tenant_id=tenant_id,
            username=username or email.split('@')[0],
            email=email,
            password_hash=get_password_hash(oauth_id),  # 使用 OAuth ID 作为密码
            is_active=True
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    # 获取用户角色和权限
    roles = [role.code for role in user.roles]
    permissions = []
    for role in user.roles:
        permissions.extend([perm.code for perm in role.permissions])
    permissions = list(set(permissions))
    
    # 创建令牌
    token_data = create_token_payload(
        user_id=user.id,
        tenant_id=tenant_id,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # 重定向到前端，携带 token
    frontend_url = settings.CORS_ORIGINS[0] if settings.CORS_ORIGINS else "http://localhost:5173"
    return RedirectResponse(
        url=f"{frontend_url}/oauth/callback?access_token={access_token}&refresh_token={refresh_token}"
    )

