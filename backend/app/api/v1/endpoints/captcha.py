"""
验证码相关 API
"""
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from app.core.captcha import captcha_service
from app.core.snowflake import snowflake
from app.core.dependencies import get_current_tenant
from app.core.tenant import TenantContext

router = APIRouter()


class CaptchaResponse(BaseModel):
    """验证码响应"""
    captcha_id: str
    image: str  # base64 图片


class CaptchaVerify(BaseModel):
    """验证码验证请求"""
    captcha_id: str
    code: str


class SMSRequest(BaseModel):
    """短信验证码请求"""
    phone: str


class SMSVerify(BaseModel):
    """短信验证码验证请求"""
    code_id: str
    code: str


@router.get("/image", response_model=CaptchaResponse)
async def get_image_captcha():
    """获取图片验证码"""
    captcha_id = str(snowflake.generate_id())
    image_base64, code = captcha_service.generate_captcha(captcha_id)
    
    return CaptchaResponse(
        captcha_id=captcha_id,
        image=image_base64
    )


@router.post("/verify")
async def verify_captcha(verify: CaptchaVerify):
    """验证图片验证码"""
    is_valid = captcha_service.verify_captcha(verify.captcha_id, verify.code)
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期"
        )
    
    return {"status": "success", "message": "验证码正确"}


@router.post("/sms/send")
async def send_sms_code(
    request: SMSRequest,
    tenant_context: TenantContext = Depends(get_current_tenant)
):
    """发送短信验证码"""
    code_id = captcha_service.send_sms_code(request.phone, tenant_context.tenant_id)
    
    return {
        "status": "success",
        "code_id": code_id,
        "message": "验证码已发送"
    }


@router.post("/sms/verify")
async def verify_sms_code(verify: SMSVerify):
    """验证短信验证码"""
    is_valid = captcha_service.verify_sms_code(verify.code_id, verify.code)
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期"
        )
    
    return {"status": "success", "message": "验证码正确"}

