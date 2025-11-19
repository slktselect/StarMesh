from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends
from app.core.dependencies import get_current_tenant
from app.core.tenant import TenantContext
from app.services.storage import StorageService

router = APIRouter()


@router.post("/", status_code=201)
async def upload_file(file: UploadFile = File(...), tenant: TenantContext = Depends(get_current_tenant)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="empty file")
    service = StorageService()
    res = await service.store_file(content, file.filename)
    return {
        "tenant_id": tenant.tenant_id,
        "filename": file.filename,
        "size": len(content),
        "cid": res.get("cid"),
        "url": res.get("url"),
    }