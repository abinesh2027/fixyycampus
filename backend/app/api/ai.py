from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from app.api.deps import current_user, require_role
from app.schemas.models import AnalyzeBody
from app.services.ai import analyze
from app.core.config import settings
import base64
router=APIRouter(prefix='/api/ai',tags=['AI'])
@router.post('/analyze')
async def analyze_text(body:AnalyzeBody,user=Depends(current_user)):
    return (await analyze(body.description)).model_dump()
@router.post('/image-analyze')
async def analyze_image(description:str='',image:UploadFile=File(...),user=Depends(current_user)):
    if image.content_type not in {'image/jpeg','image/png','image/webp'}: raise HTTPException(415,'Upload a PNG, JPG, or WEBP image.')
    content=await image.read(settings.upload_max_bytes+1)
    if len(content)>settings.upload_max_bytes: raise HTTPException(413,'Image exceeds the 10 MB limit.')
    return (await analyze(description or 'Describe only visible maintenance issues; be cautious.',f'data:{image.content_type};base64,{base64.b64encode(content).decode()}')).model_dump()
@router.post('/voice-transcribe')
async def transcribe(audio:UploadFile=File(...),language:str=Form('en'),user=Depends(current_user)):
    if language not in {'en','ta'}: raise HTTPException(422,'Supported transcription languages are English (en) and Tamil (ta).')
    content=await audio.read(settings.upload_max_bytes+1)
    if len(content)>settings.upload_max_bytes: raise HTTPException(413,'Audio exceeds the 10 MB limit.')
    mime_type=(audio.content_type or 'audio/webm').split(';',1)[0].strip().lower()
    if settings.openai_api_key:
        import httpx
        try:
            async with httpx.AsyncClient(timeout=60) as c:
                r=await c.post('https://api.openai.com/v1/audio/transcriptions',headers={'Authorization':f'Bearer {settings.openai_api_key}'},data={'model':settings.openai_transcription_model,'language':language},files={'file':(audio.filename or 'voice.webm',content,mime_type)})
                r.raise_for_status()
                result=r.json()
                if result.get('text','').strip(): return result
                raise HTTPException(502,'No speech was detected. Please try again.')
        except HTTPException: raise
        except Exception as e: raise HTTPException(502,'Speech transcription service failed.') from e
    if not settings.gemini_api_key:
        raise HTTPException(503,'Voice transcription is not configured. Add a Gemini API key to the backend settings.')
    import httpx
    from urllib.parse import quote
    language_name='Tamil' if language=='ta' else 'English'
    payload={'contents':[{'parts':[{'text':f'Transcribe the spoken words in this audio exactly. The expected language is {language_name}. Return only the transcript, without labels or extra commentary.'},{'inline_data':{'mime_type':mime_type,'data':base64.b64encode(content).decode('ascii')}}]}],'generationConfig':{'temperature':0}}
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{quote(settings.gemini_model,safe="-_.")}:generateContent'
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r=await c.post(url,headers={'x-goog-api-key':settings.gemini_api_key},json=payload)
            r.raise_for_status()
            data=r.json()
            transcript=' '.join(part.get('text','') for part in data.get('candidates',[{}])[0].get('content',{}).get('parts',[]) if part.get('text')).strip()
            if not transcript: raise HTTPException(502,'No speech was detected. Please try again.')
            return {'text':transcript}
    except HTTPException: raise
    except Exception as e: raise HTTPException(502,'Speech transcription failed. Please try again.') from e
