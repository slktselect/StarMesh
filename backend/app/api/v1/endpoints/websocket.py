"""
WebSocket 实时消息推送
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from typing import Dict, Set, List
import json
import asyncio
from app.core.auth import decode_token
from app.core.ws_broker import broker
from app.core.dependencies import get_current_tenant
from app.core.tenant import TenantContext
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# 连接管理
class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        # {tenant_id: {user_id: websocket}}
        self.active_connections: Dict[int, Dict[int, WebSocket]] = {}
        # {tenant_id: {role: Set[websocket]}}
        self.role_connections: Dict[int, Dict[str, Set[WebSocket]]] = {}
        # {tenant_id: Set[websocket]} 全局连接
        self.global_connections: Dict[int, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, tenant_id: int, user_id: int, roles: List[str]):
        """建立连接"""
        await websocket.accept()
        
        # 用户连接
        if tenant_id not in self.active_connections:
            self.active_connections[tenant_id] = {}
        self.active_connections[tenant_id][user_id] = websocket
        
        # 角色连接
        if tenant_id not in self.role_connections:
            self.role_connections[tenant_id] = {}
        for role in roles:
            if role not in self.role_connections[tenant_id]:
                self.role_connections[tenant_id][role] = set()
            self.role_connections[tenant_id][role].add(websocket)
        
        # 全局连接
        if tenant_id not in self.global_connections:
            self.global_connections[tenant_id] = set()
        self.global_connections[tenant_id].add(websocket)
        
        logger.info(f"用户 {user_id} (租户 {tenant_id}) 已连接 WebSocket")
    
    def disconnect(self, tenant_id: int, user_id: int, roles: List[str], websocket: WebSocket):
        """断开连接"""
        if tenant_id in self.active_connections:
            self.active_connections[tenant_id].pop(user_id, None)
        
        if tenant_id in self.role_connections:
            for role in roles:
                if role in self.role_connections[tenant_id]:
                    self.role_connections[tenant_id][role].discard(websocket)
        
        if tenant_id in self.global_connections:
            self.global_connections[tenant_id].discard(websocket)
        
        logger.info(f"用户 {user_id} (租户 {tenant_id}) 已断开 WebSocket")
    
    async def send_personal_message(self, message: dict, tenant_id: int, user_id: int):
        """发送个人消息"""
        if tenant_id in self.active_connections:
            if user_id in self.active_connections[tenant_id]:
                websocket = self.active_connections[tenant_id][user_id]
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"发送消息失败: {str(e)}")
    
    async def send_to_role(self, message: dict, tenant_id: int, role: str):
        """发送给指定角色"""
        if tenant_id in self.role_connections:
            if role in self.role_connections[tenant_id]:
                disconnected = set()
                for websocket in self.role_connections[tenant_id][role]:
                    try:
                        await websocket.send_json(message)
                    except Exception as e:
                        logger.error(f"发送消息失败: {str(e)}")
                        disconnected.add(websocket)
                
                # 清理断开的连接
                for ws in disconnected:
                    self.role_connections[tenant_id][role].discard(ws)
    
    async def send_to_tenant(self, message: dict, tenant_id: int):
        """发送给租户所有用户"""
        if tenant_id in self.global_connections:
            disconnected = set()
            for websocket in self.global_connections[tenant_id]:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"发送消息失败: {str(e)}")
                    disconnected.add(websocket)
            
            # 清理断开的连接
            for ws in disconnected:
                self.global_connections[tenant_id].discard(ws)
    
    async def broadcast(self, message: dict):
        """广播给所有租户"""
        for tenant_id in list(self.global_connections.keys()):
            await self.send_to_tenant(message, tenant_id)


manager = ConnectionManager()

async def _broker_handler(payload: dict):
    kind = payload.get("kind")
    data = payload.get("data")
    tenant_id = payload.get("tenant_id")
    if kind == "global":
        await manager.broadcast(data)
    elif kind == "tenant" and tenant_id is not None:
        await manager.send_to_tenant(data, int(tenant_id))
    elif kind == "role":
        role = payload.get("role")
        if role and tenant_id is not None:
            await manager.send_to_role(data, int(tenant_id), role)
    elif kind == "user":
        user_id = payload.get("user_id")
        if user_id is not None and tenant_id is not None:
            await manager.send_personal_message(data, int(tenant_id), int(user_id))

broker.set_handler(_broker_handler)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = None):
    """WebSocket 连接端点"""
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    try:
        # 验证 token
        payload = decode_token(token)
        tenant_id = payload.get("tenant_id")
        user_id = int(payload.get("sub"))
        roles = payload.get("roles", [])
        
        # 建立连接
        await manager.connect(websocket, tenant_id, user_id, roles)
        
        # 发送欢迎消息
        await websocket.send_json({
            "type": "connected",
            "message": "连接成功",
            "tenant_id": tenant_id,
            "user_id": user_id
        })
        
        # 保持连接并接收消息
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # 处理心跳
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                else:
                    # 处理其他消息
                    await websocket.send_json({
                        "type": "echo",
                        "data": message
                    })
            
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"处理消息失败: {str(e)}")
                break
    
    except Exception as e:
        logger.error(f"WebSocket 连接失败: {str(e)}")
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
    finally:
        # 清理连接
        if 'tenant_id' in locals() and 'user_id' in locals() and 'roles' in locals():
            manager.disconnect(tenant_id, user_id, roles, websocket)


@router.post("/send")
async def send_message(
    message: dict,
    tenant_context: TenantContext = Depends(get_current_tenant)
):
    """发送消息（需要权限）"""
    message_type = message.get("type", "tenant")  # global, tenant, role, user
    content = message.get("content", "")
    target_role = message.get("role")
    target_user_id = message.get("user_id")
    
    msg = {
        "type": "notification",
        "content": content,
        "timestamp": asyncio.get_event_loop().time()
    }

    envelope = {
        "kind": message_type,
        "tenant_id": tenant_context.tenant_id,
        "role": target_role,
        "user_id": target_user_id,
        "data": msg,
    }

    await broker.publish("ws:events", envelope)
    return {"status": "queued"}

