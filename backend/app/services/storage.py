from typing import Optional, Dict
import httpx
from app.core.config import settings


class StorageService:
    def __init__(self):
        self.backend = (settings.STORAGE_BACKEND or "ipfs").lower()

    async def store_file(self, content: bytes, filename: str) -> Dict:
        if self.backend == "web3":
            return await self._store_web3(content, filename)
        return await self._store_ipfs(content, filename)

    async def _store_ipfs(self, content: bytes, filename: str) -> Dict:
        api_url = settings.IPFS_API_URL or "https://ipfs.infura.io:5001"
        url = api_url.rstrip("/") + "/api/v0/add"
        headers = {}
        if settings.IPFS_API_TOKEN:
            headers["Authorization"] = f"Bearer {settings.IPFS_API_TOKEN}"
        async with httpx.AsyncClient(timeout=60) as client:
            files = {"file": (filename, content)}
            resp = await client.post(url, files=files, headers=headers)
            resp.raise_for_status()
            data = resp.json() if resp.headers.get("content-type","{}").startswith("application/json") else None
            if not data:
                txt = resp.text.strip()
                try:
                    import json
                    data = json.loads(txt)
                except Exception:
                    raise
            cid = data.get("Hash") or data.get("cid")
            gateway_base = settings.IPFS_GATEWAY_BASE or "https://ipfs.io/ipfs"
            return {"cid": cid, "url": f"{gateway_base.rstrip('/')}/{cid}"}

    async def _store_web3(self, content: bytes, filename: str) -> Dict:
        token = settings.WEB3_STORAGE_TOKEN
        if not token:
            raise ValueError("WEB3_STORAGE_TOKEN not configured")
        url = "https://api.web3.storage/upload"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream"}
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, content=content, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            cid = data.get("cid") or data.get("value", {}).get("cid")
            gateway_base = settings.IPFS_GATEWAY_BASE or "https://w3s.link/ipfs"
            return {"cid": cid, "url": f"{gateway_base.rstrip('/')}/{cid}"}