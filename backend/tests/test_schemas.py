import pytest
from pydantic import ValidationError
from app.schemas.models import Analysis, AnalyzeBody, StatusBody

def test_analysis_rejects_unknown_category():
    with pytest.raises(ValidationError):
        Analysis(category='Security',priority='High',summary='Unknown issue',department='Admin review',recommended_action='Inspect',confidence=.8,needs_human_review=True)

def test_analysis_rejects_confidence_out_of_range():
    with pytest.raises(ValidationError):
        Analysis(category='Electrical',priority='High',summary='Exposed wire',department='Electrical',recommended_action='Inspect',confidence=1.4,needs_human_review=True)

def test_description_has_minimum_length():
    with pytest.raises(ValidationError): AnalyzeBody(description='bad')

def test_resolution_requires_note_at_api_boundary_documented_schema_accepts_status():
    assert StatusBody(status='Resolved',comment='Replaced damaged valve').status == 'Resolved'
