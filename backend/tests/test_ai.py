import asyncio
from app.services import ai

def test_ai_schema_validation(monkeypatch):
    from app.schemas.models import Analysis
    raw={'category':'Plumbing','priority':'Medium','summary':'Tap leaking in washroom','department':'Plumbing','recommended_action':'Inspect and repair tap','confidence':.91,'needs_human_review':False,'duplicate_candidates':[]}
    async def fake_call(*args,**kwargs): return Analysis.model_validate(raw)
    monkeypatch.setattr(ai,'analyze',fake_call)
    result=asyncio.run(ai.analyze('A tap is leaking in the washroom.'))
    assert result.category=='Plumbing' and result.confidence==.91
