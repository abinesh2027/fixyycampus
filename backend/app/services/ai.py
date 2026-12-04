import json, re
from typing import Optional
import httpx
from fastapi import HTTPException
from app.core.config import settings
from app.schemas.models import Analysis

INSTRUCTIONS = '''You triage campus maintenance reports. Use only details explicitly in the report. Do not invent location, cause, or damage. Choose exactly one category from Electrical, IT Support, Plumbing, Housekeeping, Civil Maintenance, Other. Priority is Low, Medium, or High; use High only for immediate safety, major service disruption, flooding, fire, exposed wiring, or similarly urgent evidence. Summarize briefly, state a cautious recommended next step, and set needs_human_review when confidence is below .7, urgency is ambiguous, or details conflict. Return JSON only with keys category, priority, summary, department, recommended_action, confidence, needs_human_review, duplicate_candidates (empty list). Department name should match category or Admin review for Other.'''

async def analyze(description: str, image_data: Optional[str] = None) -> Analysis:
    if settings.openai_api_key:
        body={'model':settings.openai_model,'response_format':{'type':'json_object'},'messages':[{'role':'system','content':INSTRUCTIONS},{'role':'user','content':[{'type':'text','text':description}]+([{'type':'image_url','image_url':{'url':image_data}}] if image_data else [])}]}
        url='https://api.openai.com/v1/chat/completions';headers={'Authorization':f'Bearer {settings.openai_api_key}'}
    elif settings.gemini_api_key:
        body={'system_instruction':{'parts':[{'text':INSTRUCTIONS}]},'contents':[{'parts':[{'text':description}]}],'generationConfig':{'responseMimeType':'application/json','responseSchema':{'type':'OBJECT','properties':{'category':{'type':'STRING'},'priority':{'type':'STRING'},'summary':{'type':'STRING'},'department':{'type':'STRING'},'recommended_action':{'type':'STRING'},'confidence':{'type':'NUMBER'},'needs_human_review':{'type':'BOOLEAN'},'duplicate_candidates':{'type':'ARRAY','items':{'type':'STRING'}}},'required':['category','priority','summary','department','recommended_action','confidence','needs_human_review','duplicate_candidates']}}}
        if image_data:
            mime, raw=image_data.split(';base64,',1);body['contents'][0]['parts'].append({'inline_data':{'mime_type':mime.split(':')[1],'data':raw}})
        # Keep the API key out of the URL so HTTP request logs cannot record it.
        url=f'https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent';headers={'x-goog-api-key':settings.gemini_api_key}
    else: raise HTTPException(503,'AI analysis is unavailable. Configure OPENAI_API_KEY or GEMINI_API_KEY.')
    try:
        async with httpx.AsyncClient(timeout=45) as client: res=await client.post(url,headers=headers,json=body);res.raise_for_status();data=res.json()
        raw=data['choices'][0]['message']['content'] if 'choices' in data else data['candidates'][0]['content']['parts'][0]['text']
        raw=re.sub(r'^```(?:json)?|```$','',raw.strip(),flags=re.I).strip()
        return Analysis.model_validate(json.loads(raw))
    except HTTPException: raise
    except Exception as exc: raise HTTPException(502,'AI provider returned an invalid or unavailable response.') from exc
