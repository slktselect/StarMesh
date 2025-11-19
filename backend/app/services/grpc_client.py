import asyncio
import grpc
from typing import Optional, List
from app.core.config import settings
from app.core.service_discovery import ServiceDiscovery


class BalancedGRPCClient:
    def __init__(self, service_name: Optional[str] = None, endpoints: Optional[List[str]] = None):
        self.service_name = service_name
        self.endpoints = endpoints or []
        self._idx = 0
        self.channel: Optional[grpc.aio.Channel] = None
        self.discovery = ServiceDiscovery(settings.REGISTRY_PROVIDER or "none", settings.CONSUL_HOST, settings.CONSUL_PORT)

    async def _refresh(self):
        if self.service_name:
            eps = await self.discovery.resolve(self.service_name)
            if eps:
                self.endpoints = eps

    def _pick(self) -> Optional[str]:
        if not self.endpoints:
            return None
        ep = self.endpoints[self._idx % len(self.endpoints)]
        self._idx += 1
        return ep

    async def __aenter__(self):
        await self._refresh()
        target = self._pick()
        if not target:
            raise RuntimeError("no endpoints for grpc client")
        self.channel = grpc.aio.insecure_channel(target)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.channel:
            await self.channel.close()

    def metadata(self, tenant_id: int, user_id: int, permissions: list) -> tuple:
        return (
            ("x-tenant-id", str(tenant_id)),
            ("x-user-id", str(user_id)),
            ("x-permissions", ",".join(permissions)),
        )


def get_grpc_channel(service_name: Optional[str] = None, endpoints: Optional[List[str]] = None) -> grpc.aio.Channel:
    if endpoints:
        target = endpoints[0]
        return grpc.aio.insecure_channel(target)
    if service_name:
        sd = ServiceDiscovery(settings.REGISTRY_PROVIDER or "none", settings.CONSUL_HOST, settings.CONSUL_PORT)
        loop = asyncio.get_event_loop()
        eps = loop.run_until_complete(sd.resolve(service_name))
        if not eps:
            raise RuntimeError("no endpoints for grpc channel")
        return grpc.aio.insecure_channel(eps[0])

