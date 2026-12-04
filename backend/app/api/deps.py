from typing import Optional
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services.supabase import get_admin
from app.core.config import settings
security = HTTPBearer(auto_error=False)

def current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not credentials: raise HTTPException(401, 'Sign in to continue.')
    try:
        user = get_admin().auth.get_user(credentials.credentials).user
        if not user: raise ValueError('missing user')
        result = get_admin().table('profiles').select('*').eq('id', user.id).single().execute()
        return result.data
    except HTTPException: raise
    except Exception as exc: raise HTTPException(401, 'Your session is invalid or expired.') from exc

def require_role(*roles):
    def check(user=Depends(current_user)):
        if user.get('role') not in roles: raise HTTPException(403, 'You do not have permission to perform this action.')
        return user
    return check

def assert_configured():
    if not settings.supabase_url: raise HTTPException(503, 'Supabase is not configured.')
