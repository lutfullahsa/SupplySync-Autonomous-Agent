import os
import base64
import hashlib
from typing import Optional
from cryptography.fernet import Fernet

def _get_cipher() -> Fernet:
    raw_secret = os.getenv("SECRET_KEY", "supplysync-default-enterprise-secret-key-2026")
    digest = hashlib.sha256(raw_secret.encode("utf-8")).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)

def encrypt_secret(plain_text: Optional[str]) -> Optional[str]:
    if not plain_text:
        return None
    if plain_text.startswith("enc::"):
        return plain_text
    token = _get_cipher().encrypt(plain_text.encode("utf-8")).decode("utf-8")
    return f"enc::{token}"

def decrypt_secret(cipher_text: Optional[str]) -> Optional[str]:
    if not cipher_text:
        return None
    if not cipher_text.startswith("enc::"):
        return cipher_text
    raw_token = cipher_text.removeprefix("enc::").encode("utf-8")
    return _get_cipher().decrypt(raw_token).decode("utf-8")
