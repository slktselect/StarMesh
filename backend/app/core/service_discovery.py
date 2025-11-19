import os
import json
import httpx
from typing import List


class ServiceDiscovery:
    def __init__(self, provider: str, consul_host: str = None, consul_port: int = None):
        self.provider = (provider or "none").lower()
        self.consul_host = consul_host or os.getenv("CONSUL_HOST", "localhost")
        self.consul_port = int(consul_port or os.getenv("CONSUL_PORT", "8500"))

    async def resolve(self, name: str) -> List[str]:
        if self.provider == "consul":
            return await self._resolve_consul(name)
        env_key = f"{name.upper()}_ENDPOINTS"
        raw = os.getenv(env_key)
        if raw:
            return [e.strip() for e in raw.split(",") if e.strip()]
        return []

    async def _resolve_consul(self, name: str) -> List[str]:
        base = f"http://{self.consul_host}:{self.consul_port}"
        url = f"{base}/v1/health/service/{name}?passing=true"
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(url)
            r.raise_for_status()
            arr = r.json()
        eps = []
        for item in arr:
            svc = item.get("Service", {})
            addr = svc.get("Address") or item.get("Node", {}).get("Address")
            port = svc.get("Port")
            if addr and port:
                eps.append(f"{addr}:{port}")
        return eps