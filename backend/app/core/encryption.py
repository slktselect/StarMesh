"""
敏感信息加密/解密
"""
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
from app.core.config import settings


class EncryptionService:
    """加密服务"""
    
    def __init__(self, key: str = None):
        if key is None:
            key = settings.ENCRYPTION_KEY
        
        # 确保密钥长度为 32 字节
        if len(key) < 32:
            key = key.ljust(32, '0')
        elif len(key) > 32:
            key = key[:32]
        
        # 使用 PBKDF2 派生密钥
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'fastapi_salt_2024',
            iterations=100000,
            backend=default_backend()
        )
        key_bytes = base64.urlsafe_b64encode(kdf.derive(key.encode()))
        self.cipher = Fernet(key_bytes)
    
    def encrypt(self, plaintext: str) -> str:
        """加密文本"""
        if not plaintext:
            return ""
        return self.cipher.encrypt(plaintext.encode()).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """解密文本"""
        if not ciphertext:
            return ""
        try:
            return self.cipher.decrypt(ciphertext.encode()).decode()
        except Exception:
            return ""


# 全局实例
encryption_service = EncryptionService()

