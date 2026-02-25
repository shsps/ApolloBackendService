from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from app.core.settings import CRED_ENC_KEY

_fernet = Fernet(CRED_ENC_KEY.encode() if isinstance(CRED_ENC_KEY, str) else CRED_ENC_KEY)

def encrypt_text(plain: str) -> str:
    token = _fernet.encrypt(plain.encode("utf-8"))
    return token.decode("utf-8")

def decrypt_text(token: str) -> str:
    try:
        plain = _fernet.decrypt(token.encode("utf-8"))
        return plain.decode("utf-8")
    except InvalidToken:
        # 表示 key 不對或資料被改壞
        raise ValueError("Decrypt failed: invalid token or wrong key")