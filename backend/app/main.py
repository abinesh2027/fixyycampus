from collections import defaultdict, deque
from time import time
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.services.supabase import configured
from app.api import auth, complaints, ai, misc, community

app=FastAPI(title='CampusFix AI API',version='1.0.0',description='Campus issue reporting, AI triage, and operations workflow.')
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(name)s %(message)s')
logger=logging.getLogger('campusfix.api')
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.frontend_origins.split(',')],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
app.include_router(auth.router);app.include_router(complaints.router);app.include_router(ai.router);app.include_router(misc.router);app.include_router(community.router)
requests=defaultdict(deque)
@app.middleware('http')
async def rate_limit(request:Request,call_next):
    now=time();bucket=requests[request.client.host if request.client else 'unknown'];while_cut=now-60
    while bucket and bucket[0]<while_cut: bucket.popleft()
    if len(bucket)>=settings.rate_limit_per_minute: return JSONResponse({'detail':'Rate limit exceeded. Try again shortly.'},status_code=429)
    bucket.append(now)
    try:
        response=await call_next(request)
        logger.info('%s %s -> %s',request.method,request.url.path,response.status_code)
        return response
    except Exception:
        logger.exception('Unhandled API error for %s %s',request.method,request.url.path)
        raise
@app.get('/api/health',tags=['system'])
def health(): return {'status':'ok','service':'campusfix-ai','supabase_configured':configured(settings.supabase_url) and configured(settings.supabase_anon_key),'ai_configured':configured(settings.openai_api_key) or configured(settings.gemini_api_key)}
