from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, EmailStr
from app.api.deps import current_user, require_role
from app.services.supabase import get_admin
from app.schemas.models import ReadBody
router=APIRouter(tags=['campus data'])
class DepartmentBody(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    description:str=Field(default='',max_length=500)
    active:bool=True
class StaffCreateBody(BaseModel):
    full_name:str=Field(min_length=2,max_length=100)
    email:EmailStr
    department_id:str
    password:str=Field(min_length=8,max_length=128)

@router.get('/api/admin/workers')
def list_workers(user=Depends(require_role('admin'))):
    admin=get_admin(); rows=admin.table('profiles').select('id,full_name,email,department_id,created_at,departments(name)').eq('role','staff').order('created_at',desc=True).execute().data or []
    result=[]
    for row in rows:
        auth_user=admin.auth.admin.get_user_by_id(row['id']).user
        row['account_active']=bool(auth_user and auth_user.email_confirmed_at)
        row['department_name']=(row.pop('departments',None) or {}).get('name')
        result.append(row)
    return result

@router.post('/api/admin/workers',status_code=201)
def create_worker(body:StaffCreateBody,user=Depends(require_role('admin'))):
    admin=get_admin()
    if not admin.table('departments').select('id').eq('id',body.department_id).eq('active',True).maybe_single().execute().data:
        raise HTTPException(422,'Choose an active department.')
    try:
        created=admin.auth.admin.create_user({'email':str(body.email),'password':body.password,'email_confirm':True,'user_metadata':{'full_name':body.full_name.strip()}})
        auth_user=created.user
        if not auth_user: raise ValueError('Supabase did not create the worker account')
        updated=admin.table('profiles').update({'full_name':body.full_name.strip(),'role':'staff','department_id':body.department_id}).eq('id',auth_user.id).execute().data
        if not updated: raise ValueError('The new auth user has no matching profile row')
        return {'id':auth_user.id,'email':str(body.email),'full_name':body.full_name.strip(),'department_id':body.department_id,'account_active':True}
    except HTTPException: raise
    except Exception as e:
        message=str(e).lower()
        if 'already registered' in message or 'already been registered' in message:
            detail='This email already has a CampusFix account. Use another email or manage the existing account.'
        else:
            detail='Could not create the worker account. Check the email, password, and department, then try again.'
        raise HTTPException(400,detail) from e
@router.get('/api/departments')
def departments(user=Depends(current_user)):
    return get_admin().table('departments').select('*').eq('active',True).order('name').execute().data or []
@router.get('/api/admin/departments')
def all_departments(user=Depends(require_role('admin'))):
    return get_admin().table('departments').select('*').order('name').execute().data or []
@router.post('/api/admin/departments',status_code=201)
def create_department(body:DepartmentBody,user=Depends(require_role('admin'))):
    try: return get_admin().table('departments').insert(body.model_dump()).execute().data[0]
    except Exception as e: raise HTTPException(409,'Department name is already in use.') from e
@router.patch('/api/admin/departments/{department_id}')
def update_department(department_id:str,body:DepartmentBody,user=Depends(require_role('admin'))):
    try: result=get_admin().table('departments').update(body.model_dump()).eq('id',department_id).execute().data
    except Exception as e: raise HTTPException(409,'Could not update department.') from e
    if not result: raise HTTPException(404,'Department not found.')
    return result[0]
@router.get('/api/notifications')
def notifications(user=Depends(current_user)):
    return get_admin().table('notifications').select('*').eq('user_id',user['id']).order('created_at',desc=True).limit(100).execute().data or []
@router.patch('/api/notifications/{notification_id}/read')
def read_notification(notification_id:str,body:ReadBody,user=Depends(current_user)):
    r=get_admin().table('notifications').update({'is_read':body.is_read}).eq('id',notification_id).eq('user_id',user['id']).execute().data
    if not r: raise HTTPException(404,'Notification not found.')
    return r[0]
@router.get('/api/admin/analytics')
def analytics(user=Depends(current_user)):
    q=get_admin().table('complaints').select('id,status,priority,department_id,created_at')
    if user['role']=='staff': q=q.eq('department_id',user.get('department_id'))
    elif user['role']=='student': q=q.eq('user_id',user['id'])
    rows=q.execute().data or []; total=len(rows); resolved=sum(x['status']=='Resolved' for x in rows)
    stats={'total':total,'pending':sum(x['status'] in ('Submitted','Assigned') for x in rows),'in_progress':sum(x['status']=='In Progress' for x in rows),'resolved':resolved,'high_priority':sum(x['priority']=='High' for x in rows),'resolution_rate':round(resolved/total*100) if total else 0}
    from collections import Counter
    bymonth=Counter((x['created_at'] or '')[:7] for x in rows); monthly=[{'month':k,'reports':v} for k,v in sorted(bymonth.items())[-6:]]
    bydept=Counter(x.get('department_id') or 'Unassigned' for x in rows)
    names={x['id']:x['name'] for x in get_admin().table('departments').select('id,name').execute().data or []}
    department_distribution=[{'department':names.get(k,'Admin review'),'reports':v} for k,v in bydept.items()]
    return {'stats':stats,'monthly':monthly,'department_distribution':department_distribution}

class CampusPointBody(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=200)
    active: bool = True

class DuplicateGroupBody(BaseModel):
    duplicate_ids: list[str] = Field(min_length=1, max_length=20)

@router.get('/api/campus-points')
def campus_points(user=Depends(current_user)):
    return get_admin().table('campus_points').select('id,name,location,active').eq('active', True).order('name').execute().data or []

@router.get('/api/admin/campus-points')
def all_campus_points(user=Depends(require_role('admin'))):
    return get_admin().table('campus_points').select('*').order('name').execute().data or []

@router.post('/api/admin/campus-points', status_code=201)
def create_campus_point(body: CampusPointBody, user=Depends(require_role('admin'))):
    try:
        return get_admin().table('campus_points').insert(body.model_dump()).execute().data[0]
    except Exception as exc:
        raise HTTPException(409, 'That QR point name is already in use.') from exc

@router.patch('/api/admin/campus-points/{point_id}')
def update_campus_point(point_id: str, body: CampusPointBody, user=Depends(require_role('admin'))):
    try:
        rows = get_admin().table('campus_points').update(body.model_dump()).eq('id', point_id).execute().data
    except Exception as exc:
        raise HTTPException(409, 'Could not update this QR point.') from exc
    if not rows:
        raise HTTPException(404, 'QR point not found.')
    return rows[0]

@router.get('/api/admin/duplicates')
def duplicate_suggestions(user=Depends(require_role('admin'))):
    admin = get_admin()
    rows = admin.table('complaints').select('id,ticket_number,title,category,status,location,duplicate_of').neq('status','Resolved').is_('duplicate_of','null').order('created_at',desc=True).limit(300).execute().data or []
    analyses = admin.table('ai_analysis').select('complaint_id,duplicate_candidates').execute().data or []
    by_id = {row['id']: row for row in rows}
    suggestions = []
    seen = set()
    for analysis in analyses:
        source = by_id.get(analysis['complaint_id'])
        if not source:
            continue
        for candidate_id in analysis.get('duplicate_candidates') or []:
            candidate = by_id.get(candidate_id)
            if not candidate or candidate['id'] == source['id']:
                continue
            pair = tuple(sorted((source['id'], candidate['id'])))
            if pair in seen:
                continue
            seen.add(pair)
            suggestions.append({'primary': source, 'candidate': candidate})
    return suggestions[:100]

@router.post('/api/admin/complaints/{complaint_id}/duplicate-cluster')
def group_duplicate_reports(complaint_id: str, body: DuplicateGroupBody, user=Depends(require_role('admin'))):
    admin = get_admin()
    root = admin.table('complaints').select('id,duplicate_of').eq('id', complaint_id).maybe_single().execute().data
    if not root:
        raise HTTPException(404, 'Primary report not found.')
    canonical_id = root.get('duplicate_of') or root['id']
    ids = [item for item in dict.fromkeys(body.duplicate_ids) if item != canonical_id]
    for item_id in ids:
        row = admin.table('complaints').select('id,duplicate_of').eq('id', item_id).maybe_single().execute().data
        if not row:
            raise HTTPException(404, 'One of the selected reports was not found.')
        target = row.get('duplicate_of') or row['id']
        if target != canonical_id:
            admin.table('complaints').update({'duplicate_of': canonical_id}).eq('id', row['id']).execute()
    return {'primary_id': canonical_id, 'grouped_count': len(ids)}
