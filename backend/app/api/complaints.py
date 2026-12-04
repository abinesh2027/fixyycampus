import uuid, mimetypes
from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from app.api.deps import current_user, require_role
from app.services.supabase import get_admin
from app.services.ai import analyze
from app.schemas.models import StatusBody, ResolutionVerifyBody, AssignmentBody
from app.core.config import settings
router=APIRouter(prefix='/api/complaints',tags=['complaints'])

def base_query(user):
    q=get_admin().table('complaints').select('*, departments(name)')
    if user['role']=='student': q=q.eq('user_id',user['id'])
    elif user['role']=='staff':
        if user.get('department_id'): q=q.or_(f'department_id.eq.{user["department_id"]},user_id.eq.{user["id"]}')
        else: q=q.eq('user_id',user['id'])
    return q

@router.get('')
def list_complaints(user=Depends(current_user)):
    rows=base_query(user).order('created_at',desc=True).execute().data or []
    worker_ids=list({row.get('assigned_worker_id') for row in rows if row.get('assigned_worker_id')})
    worker_rows=get_admin().table('profiles').select('id,full_name').in_('id',worker_ids).execute().data or [] if worker_ids else []
    worker_names={worker['id']:worker['full_name'] for worker in worker_rows}
    for row in rows:
        row['department_name']=(row.pop('departments',None) or {}).get('name')
        row['assigned_worker_name']=worker_names.get(row.get('assigned_worker_id'))
        if user['role']=='staff' and row.get('is_anonymous'):
            row['user_id']=None
    return rows

@router.post('',status_code=201)
async def create_complaint(title:str=Form(...),description:str=Form(...),location:str=Form(...),is_anonymous:bool=Form(False),campus_point_id:Optional[str]=Form(None),image:Optional[UploadFile]=File(None),user=Depends(require_role('student','staff'))):
    if len(title)>120 or len(description)<8 or len(description)>3000 or len(location)>200: raise HTTPException(422,'Please check the title, description, and location.')
    admin=get_admin(); image_url=None; image_data=None; point=None
    if campus_point_id:
        point=admin.table('campus_points').select('id,location').eq('id',campus_point_id).eq('active',True).maybe_single().execute().data
        if not point: raise HTTPException(422,'This campus QR point is unavailable. Remove it or choose a location manually.')
        location=point['location']
    if image:
        if image.content_type not in {'image/jpeg','image/png','image/webp'}: raise HTTPException(415,'Upload a PNG, JPG, or WEBP image.')
        content=await image.read(settings.upload_max_bytes+1)
        if len(content)>settings.upload_max_bytes: raise HTTPException(413,'Image exceeds the 10 MB size limit.')
        import base64
        image_data=f'data:{image.content_type};base64,{base64.b64encode(content).decode()}'
        key=f'{user["id"]}/{uuid.uuid4()}.{mimetypes.guess_extension(image.content_type) or ".img"}'
        try:
            admin.storage.from_('complaint-images').upload(key,content,{'content-type':image.content_type,'upsert':'false'})
            image_url=admin.storage.from_('complaint-images').create_signed_url(key,60*60*24*365)['signedURL']
        except Exception as e: raise HTTPException(502,'Image storage is unavailable. Check the private complaint-images bucket.') from e
    result=await analyze(description,image_data)
    departments=admin.table('departments').select('id,name').eq('active',True).execute().data or []
    department=next((d for d in departments if d['name'].lower()==result.department.lower()),None)
    candidates=[]
    try:
        candidates=admin.rpc('find_similar_complaints',{'query_text':f'{title}. {description}','match_count':5}).execute().data or []
    except Exception: pass
    inserted=admin.table('complaints').insert({'user_id':user['id'],'ticket_number':f'CF-{datetime.now(timezone.utc):%y%m%d}-{uuid.uuid4().hex[:6].upper()}','title':title.strip(),'description':description.strip(),'category':result.category,'priority':result.priority,'status':'Assigned' if department else 'Submitted','department_id':department['id'] if department else None,'location':location.strip(),'campus_point_id':point['id'] if point else None,'image_url':image_url,'ai_summary':result.summary,'is_anonymous':is_anonymous}).execute().data[0]
    analysis=result.model_dump();analysis['duplicate_candidates']=[x.get('id') for x in candidates];analysis['model_name']='configured-provider'
    admin.table('ai_analysis').insert({'complaint_id':inserted['id'],**analysis}).execute()
    admin.table('complaint_updates').insert({'complaint_id':inserted['id'],'updated_by':user['id'],'old_status':None,'new_status':inserted['status'],'comment':'Report submitted; AI triage completed.'}).execute()
    admin.table('notifications').insert({'user_id':user['id'],'complaint_id':inserted['id'],'message':f'Report {inserted["ticket_number"]} was received.'}).execute()
    if result.priority=='High' or result.needs_human_review or not department:
        admins=admin.table('profiles').select('id').eq('role','admin').execute().data or []
        recipients=[a['id'] for a in admins]
        if result.priority=='High' and department:
            staff=admin.table('profiles').select('id').eq('role','staff').eq('department_id',department['id']).execute().data or []
            recipients.extend(w['id'] for w in staff)
        recipients=list(dict.fromkeys(recipients))
        if recipients:
            prefix='High priority alert' if result.priority=='High' else 'Review requested'
            message=f'{prefix}: {inserted["ticket_number"]} — {title} ({location})'
            admin.table('notifications').insert([{'user_id':recipient,'complaint_id':inserted['id'],'message':message} for recipient in recipients]).execute()
    inserted['department_name']=department['name'] if department else None
    return inserted

@router.get('/{complaint_id}')
def get_complaint(complaint_id:str,user=Depends(current_user)):
    row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    row['department_name']=(row.pop('departments',None) or {}).get('name')
    if row.get('assigned_worker_id'):
        worker= get_admin().table('profiles').select('full_name').eq('id',row['assigned_worker_id']).maybe_single().execute().data
        row['assigned_worker_name']=worker['full_name'] if worker else None
    else:
        row['assigned_worker_name']=None
    if user['role']=='staff' and row.get('is_anonymous'):
        row['user_id']=None
    return row

@router.get('/{complaint_id}/assignment-options')
def assignment_options(complaint_id:str,user=Depends(require_role('admin','staff'))):
    row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    if user['role']=='staff' and row.get('department_id')!=user.get('department_id'):
        raise HTTPException(403,'This report is outside your department.')
    department_id=row.get('department_id')
    if not department_id: return []
    return get_admin().table('profiles').select('id,full_name').eq('role','staff').eq('department_id',department_id).order('full_name').execute().data or []

@router.patch('/{complaint_id}/assignment')
def update_assignment(complaint_id:str,body:AssignmentBody,user=Depends(require_role('admin','staff'))):
    admin=get_admin();row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    if user['role']=='staff' and row.get('department_id')!=user.get('department_id'):
        raise HTTPException(403,'This report is outside your department.')
    if body.expected_completion_at and body.expected_completion_at.tzinfo is None:
        raise HTTPException(422,'Choose a valid completion date and time.')
    worker=None
    if body.assigned_worker_id:
        worker=admin.table('profiles').select('id,full_name,department_id').eq('id',body.assigned_worker_id).eq('role','staff').maybe_single().execute().data
        if not worker or worker.get('department_id')!=row.get('department_id'):
            raise HTTPException(422,'Choose a worker from this complaint’s department.')
    changes={'assigned_worker_id':body.assigned_worker_id,'expected_completion_at':body.expected_completion_at.isoformat() if body.expected_completion_at else None,'updated_at':datetime.now(timezone.utc).isoformat()}
    updated=admin.table('complaints').update(changes).eq('id',complaint_id).execute().data[0]
    parts=[]
    if worker: parts.append(f'Assigned to {worker["full_name"]}.')
    elif body.assigned_worker_id is None: parts.append('Worker assignment cleared.')
    if body.expected_completion_at: parts.append(f'Expected completion: {body.expected_completion_at.astimezone(timezone.utc).strftime("%d %b %Y, %I:%M %p UTC")} .')
    else: parts.append('Expected completion date cleared.')
    comment=' '.join(parts)
    admin.table('complaint_updates').insert({'complaint_id':complaint_id,'updated_by':user['id'],'old_status':row['status'],'new_status':row['status'],'comment':comment}).execute()
    recipients=[row['user_id']]
    if worker: recipients.append(worker['id'])
    message=f'{row["ticket_number"]}: {comment}'
    admin.table('notifications').insert([{'user_id':recipient,'complaint_id':complaint_id,'message':message} for recipient in dict.fromkeys(recipients)]).execute()
    updated['assigned_worker_name']=worker['full_name'] if worker else None
    return updated

@router.patch('/{complaint_id}/status')
def update_status(complaint_id:str,body:StatusBody,user=Depends(require_role('admin','staff'))):
    admin=get_admin();row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    if body.status=='Resolved': raise HTTPException(422,'Submit a repair photo and resolution note to mark this report resolved.')
    if user['role']=='staff' and row.get('department_id')!=user.get('department_id'): raise HTTPException(403,'This report is outside your department.')
    updated=admin.table('complaints').update({'status':body.status,'updated_at':datetime.now(timezone.utc).isoformat()}).eq('id',complaint_id).execute().data[0]
    admin.table('complaint_updates').insert({'complaint_id':complaint_id,'updated_by':user['id'],'old_status':row['status'],'new_status':body.status,'comment':body.comment.strip()}).execute()
    admin.table('notifications').insert({'user_id':row['user_id'],'complaint_id':complaint_id,'message':f'{row["ticket_number"]} is now {body.status.lower()}.{(" " + body.comment.strip()) if body.comment.strip() else ""}'}).execute()
    return updated

@router.post('/{complaint_id}/resolution')
async def submit_resolution(complaint_id:str,comment:str=Form(...),proof:UploadFile=File(...),user=Depends(require_role('admin','staff'))):
    admin=get_admin();row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    if user['role']=='staff' and row.get('department_id')!=user.get('department_id'): raise HTTPException(403,'This report is outside your department.')
    if len(comment.strip())<3: raise HTTPException(422,'Add a short explanation of the repair.')
    if proof.content_type not in {'image/jpeg','image/png','image/webp'}: raise HTTPException(415,'Upload a PNG, JPG, or WEBP repair photo.')
    content=await proof.read(settings.upload_max_bytes+1)
    if len(content)>settings.upload_max_bytes: raise HTTPException(413,'Image exceeds the 10 MB size limit.')
    key=f'{user["id"]}/resolution-{uuid.uuid4()}.{mimetypes.guess_extension(proof.content_type) or ".img"}'
    try:
        admin.storage.from_('complaint-images').upload(key,content,{'content-type':proof.content_type,'upsert':'false'})
        image_url=admin.storage.from_('complaint-images').create_signed_url(key,60*60*24*365)['signedURL']
    except Exception as exc: raise HTTPException(502,'Repair photo storage is unavailable.') from exc
    admin.table('complaints').update({'status':'Resolved','resolution_verified':False,'updated_at':datetime.now(timezone.utc).isoformat()}).eq('id',complaint_id).execute()
    admin.table('complaint_updates').insert({'complaint_id':complaint_id,'updated_by':user['id'],'old_status':row['status'],'new_status':'Resolved','comment':comment.strip(),'proof_image_url':image_url}).execute()
    admin.table('notifications').insert({'user_id':row['user_id'],'complaint_id':complaint_id,'message':f'{row["ticket_number"]} was marked resolved. Please confirm whether the repair worked.'}).execute()
    return {'status':'Resolved','resolution_verified':False,'proof_image_url':image_url}

@router.post('/{complaint_id}/verify-resolution')
def verify_resolution(complaint_id:str,body:ResolutionVerifyBody,user=Depends(require_role('student'))):
    admin=get_admin();row=admin.table('complaints').select('*').eq('id',complaint_id).eq('user_id',user['id']).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    if row['status']!='Resolved': raise HTTPException(409,'This report is not waiting for resolution confirmation.')
    if not body.accepted and len(body.comment.strip())<3: raise HTTPException(422,'Tell us briefly what still needs fixing.')
    new_status='Resolved' if body.accepted else 'In Progress'
    admin.table('complaints').update({'status':new_status,'resolution_verified':body.accepted,'updated_at':datetime.now(timezone.utc).isoformat()}).eq('id',complaint_id).execute()
    message='Student confirmed the repair.' if body.accepted else f'Student says the issue remains: {body.comment.strip()}'
    admin.table('complaint_updates').insert({'complaint_id':complaint_id,'updated_by':user['id'],'old_status':'Resolved','new_status':new_status,'comment':message}).execute()
    admins=admin.table('profiles').select('id').eq('role','admin').execute().data or []
    notify=[{'user_id':row['user_id'],'complaint_id':complaint_id,'message':message}]
    notify.extend({'user_id':a['id'],'complaint_id':complaint_id,'message':f'{row["ticket_number"]}: {message}'} for a in admins)
    admin.table('notifications').insert(notify).execute()
    return {'status':new_status,'resolution_verified':body.accepted}

@router.get('/{complaint_id}/history')
def history(complaint_id:str,user=Depends(current_user)):
    row=base_query(user).eq('id',complaint_id).maybe_single().execute().data
    if not row: raise HTTPException(404,'Report not found.')
    return get_admin().table('complaint_updates').select('*').eq('complaint_id',complaint_id).order('created_at').execute().data or []
