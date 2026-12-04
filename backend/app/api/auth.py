from fastapi import APIRouter, HTTPException, Depends, Body
from app.schemas.models import LoginBody, RegisterBody
from app.services.supabase import get_auth_client
from app.api.deps import current_user
from app.services.supabase import get_admin
from app.core.config import settings
router=APIRouter(prefix='/api/auth',tags=['authentication'])

def is_college_email(email:str)->bool:
    return email.strip().lower().endswith('@'+settings.student_email_domain.strip().lower().lstrip('@'))

@router.post('/login')
def login(body: LoginBody):
    try:
        r=get_auth_client().auth.sign_in_with_password({'email':str(body.email),'password':body.password})
        profile=get_admin().table('profiles').select('role').eq('id',r.user.id).maybe_single().execute().data
        if profile and profile.get('role')=='student' and not is_college_email(str(r.user.email or body.email)):
            raise HTTPException(403,f'Student accounts must use your college email ending in @{settings.student_email_domain}.')
        return {'access_token':r.session.access_token,'token_type':'bearer','user':r.user.model_dump()}
    except HTTPException: raise
    except Exception as e: raise HTTPException(401,'Email or password is incorrect.') from e
@router.post('/register',status_code=201)
def register(body:RegisterBody):
    if not is_college_email(str(body.email)):
        raise HTTPException(422,f'Use your college-issued email ending in @{settings.student_email_domain}.')
    try:
        client=get_auth_client();r=client.auth.sign_up({'email':str(body.email),'password':body.password,'options':{'data':{'full_name':body.full_name}}})
        if not r.user: raise ValueError('Registration failed')
        return {'access_token':r.session.access_token if r.session else None,'user':r.user.model_dump(),'message':'Account created. Verify your email, then sign in.'}
    except HTTPException: raise
    except Exception as e: raise HTTPException(400,'Could not create account. Check the email and try again.') from e
@router.get('/me')
def me(user=Depends(current_user)): return user

@router.delete('/account')
def delete_student_account(body:dict=Body(...), user=Depends(current_user)):
    if user.get('role') != 'student':
        raise HTTPException(403,'Only student accounts can be deleted here.')
    password=str(body.get('password',''))
    if not password:
        raise HTTPException(422,'Enter your current password to confirm account deletion.')
    try:
        verified=get_auth_client().auth.sign_in_with_password({'email':user['email'],'password':password})
        if not verified.user or str(verified.user.id) != str(user['id']):
            raise HTTPException(403,'Password verification failed.')
        get_admin().auth.admin.delete_user(str(user['id']))
        return {'message':'Your account has been deleted.'}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400,'Could not delete the account. Check your password and try again.') from exc
