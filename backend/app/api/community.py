from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import current_user, require_role
from app.services.supabase import get_admin

router = APIRouter(prefix='/api/community', tags=['community pulse'])


def _feed(user):
    admin = get_admin()
    rows = admin.table('complaints').select(
        'id,ticket_number,title,category,priority,status,department_id,location,created_at,is_anonymous,user_id,duplicate_of'
    ).neq('status', 'Resolved').order('created_at', desc=True).limit(100).execute().data or []
    if not rows:
        return []
    ids = [row['id'] for row in rows]
    support_rows = admin.table('complaint_support').select('complaint_id,user_id').in_('complaint_id', ids).execute().data or []
    counts = {}
    supported = set()
    for support in support_rows:
        counts[support['complaint_id']] = counts.get(support['complaint_id'], 0) + 1
        if support['user_id'] == user['id']:
            supported.add(support['complaint_id'])
    departments = {d['id']: d['name'] for d in admin.table('departments').select('id,name').execute().data or []}
    duplicate_counts = {}
    for row in rows:
        parent = row.get('duplicate_of')
        if parent:
            duplicate_counts[parent] = duplicate_counts.get(parent, 0) + 1
    for row in rows:
        row['department_name'] = departments.get(row.get('department_id'))
        row['support_count'] = counts.get(row['id'], 0)
        row['affected_count'] = row['support_count'] + 1
        row['supported_by_me'] = row['id'] in supported
        row['created_by_me'] = row.get('user_id') == user['id']
        row['duplicate_count'] = duplicate_counts.get(row['id'], 0)
        row.pop('user_id', None)
        row.pop('duplicate_of', None)
    return rows


@router.get('/issues')
def community_issues(user=Depends(current_user)):
    if user.get('role') not in {'student', 'staff', 'admin'}:
        raise HTTPException(403, 'You do not have access to the campus pulse.')
    return _feed(user)


@router.post('/issues/{complaint_id}/support')
def support_issue(complaint_id: str, user=Depends(require_role('student'))):
    admin = get_admin()
    issue = admin.table('complaints').select('id,status,user_id').eq('id', complaint_id).maybe_single().execute().data
    if not issue:
        raise HTTPException(404, 'Campus report not found.')
    if issue['status'] == 'Resolved':
        raise HTTPException(409, 'This report is already resolved.')
    if issue['user_id'] == user['id']:
        raise HTTPException(409, 'You are already counted as the reporter of this issue.')
    existing = admin.table('complaint_support').select('complaint_id').eq('complaint_id', complaint_id).eq('user_id', user['id']).maybe_single().execute().data
    if not existing:
        try:
            admin.table('complaint_support').insert({'complaint_id': complaint_id, 'user_id': user['id']}).execute()
        except Exception as exc:
            raise HTTPException(409, 'Could not add your support. Refresh and try again.') from exc
    count = admin.table('complaint_support').select('user_id', count='exact').eq('complaint_id', complaint_id).execute().count or 0
    return {'supported_by_me': True, 'support_count': count, 'affected_count': count + 1}


@router.delete('/issues/{complaint_id}/support')
def remove_support(complaint_id: str, user=Depends(require_role('student'))):
    admin = get_admin()
    admin.table('complaint_support').delete().eq('complaint_id', complaint_id).eq('user_id', user['id']).execute()
    count = admin.table('complaint_support').select('user_id', count='exact').eq('complaint_id', complaint_id).execute().count or 0
    return {'supported_by_me': False, 'support_count': count, 'affected_count': count + 1}
