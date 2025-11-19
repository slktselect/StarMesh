"""
验证码生成（图片验证码）
"""
import random
import string
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import redis
from app.core.config import settings
from typing import Tuple
import base64


class CaptchaService:
    """验证码服务"""
    
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
    
    def generate_captcha(self, captcha_id: str) -> Tuple[str, str]:
        """
        生成图片验证码
        
        Returns:
            (验证码图片base64, 验证码答案)
        """
        # 生成4位随机字符
        chars = string.ascii_uppercase + string.digits
        code = ''.join(random.choices(chars, k=4))
        
        # 创建图片
        width, height = 120, 40
        image = Image.new('RGB', (width, height), color=(255, 255, 255))
        draw = ImageDraw.Draw(image)
        
        # 绘制干扰线
        for _ in range(5):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = random.randint(0, width)
            y2 = random.randint(0, height)
            draw.line([(x1, y1), (x2, y2)], fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
        
        # 绘制验证码文字
        try:
            font = ImageFont.truetype("arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        for i, char in enumerate(code):
            x = 20 + i * 25
            y = random.randint(5, 15)
            draw.text((x, y), char, fill=(random.randint(0, 100), random.randint(0, 100), random.randint(0, 100)), font=font)
        
        # 转换为 base64
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # 存储到 Redis（5分钟过期）
        self.redis_client.setex(
            f"captcha:{captcha_id}",
            settings.CAPTCHA_EXPIRE_SECONDS,
            code.upper()
        )
        
        return f"data:image/png;base64,{img_base64}", code
    
    def verify_captcha(self, captcha_id: str, code: str) -> bool:
        """验证验证码"""
        stored_code = self.redis_client.get(f"captcha:{captcha_id}")
        if not stored_code:
            return False
        
        # 验证后删除
        self.redis_client.delete(f"captcha:{captcha_id}")
        
        return stored_code.upper() == code.upper()
    
    def send_sms_code(self, phone: str, tenant_id: int) -> str:
        """
        发送短信验证码
        
        Returns:
            验证码ID
        """
        # 生成6位数字验证码
        code = ''.join(random.choices(string.digits, k=6))
        code_id = f"{tenant_id}:{phone}:{random.randint(1000, 9999)}"
        
        # 存储到 Redis
        self.redis_client.setex(
            f"sms_code:{code_id}",
            settings.CAPTCHA_EXPIRE_SECONDS,
            code
        )
        
        # 这里应该调用实际的短信服务
        # 示例：调用阿里云、腾讯云等短信服务
        if settings.SMS_PROVIDER:
            # TODO: 实现短信发送逻辑
            pass
        
        return code_id
    
    def verify_sms_code(self, code_id: str, code: str) -> bool:
        """验证短信验证码"""
        stored_code = self.redis_client.get(f"sms_code:{code_id}")
        if not stored_code:
            return False
        
        # 验证后删除
        self.redis_client.delete(f"sms_code:{code_id}")
        
        return stored_code == code


# 全局实例
captcha_service = CaptchaService()

