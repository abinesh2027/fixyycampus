from functools import lru_cache
from supabase import create_client, Client
from app.core.config import settings
from fastapi import HTTPException

def configured(value: str) -> bool:
    v=value.strip().lower()
    return bool(v and not any(marker in v for marker in ('your-project','your_','your-','example.com')))

@lru_cache
def get_admin() -> Client:
    if not (configured(settings.supabase_url) and configured(settings.supabase_service_role_key)):
        raise HTTPException(503, 'Supabase is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.')
    return create_client(settings.supabase_url, settings.supabase_service_role_key)

def get_auth_client() -> Client:
    if not (configured(settings.supabase_url) and configured(settings.supabase_anon_key)):
        raise HTTPException(503, 'Supabase authentication is not configured.')
    return create_client(settings.supabase_url, settings.supabase_anon_key)
