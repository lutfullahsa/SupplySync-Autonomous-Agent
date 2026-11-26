import hashlib
import secrets
from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.domain import Tenant

def generate_api_key() -> tuple[str, str]:
    """Müşteriye verilecek ham anahtarı ve DB'de saklanacak hash'i üretir."""
    raw_key = f"ss_live_{secrets.token_urlsafe(24)}"
    hashed_key = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, hashed_key

def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()

def get_current_tenant(
    x_api_key: str = Header(..., description="Müşteri Tenant API Anahtarı"),
    db: Session = Depends(get_db)
) -> Tenant:
    """REST API, Streamlit ve MCP katmanları için ortak Tenant doğrulaması."""
    hashed = hash_api_key(x_api_key)
    tenant = db.query(Tenant).filter(Tenant.api_key_hash == hashed).first()
    if not tenant:
        raise HTTPException(status_code=401, detail="Geçersiz veya yetkisiz Tenant API Anahtarı")
    return tenant
