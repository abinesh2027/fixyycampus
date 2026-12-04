from typing import Literal, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, EmailStr

Category = Literal['Electrical','IT Support','Plumbing','Housekeeping','Civil Maintenance','Other']
Priority = Literal['Low','Medium','High']
Status = Literal['Submitted','Assigned','In Progress','Resolved']

class Analysis(BaseModel):
    model_config = ConfigDict(extra='forbid')
    category: Category
    priority: Priority
    summary: str = Field(min_length=4, max_length=240)
    department: str = Field(min_length=2, max_length=80)
    recommended_action: str = Field(min_length=3, max_length=240)
    confidence: float = Field(ge=0, le=1)
    needs_human_review: bool
    duplicate_candidates: list[str] = []

class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
class RegisterBody(LoginBody):
    full_name: str = Field(min_length=2, max_length=100)
class AnalyzeBody(BaseModel):
    description: str = Field(min_length=8, max_length=3000)
class StatusBody(BaseModel):
    status: Status
    comment: str = Field(default='', max_length=2000)
class ReadBody(BaseModel):
    is_read: bool = True

class ResolutionVerifyBody(BaseModel):
    accepted: bool
    comment: str = Field(default='', max_length=1000)


class AssignmentBody(BaseModel):
    assigned_worker_id: Optional[str] = None
    expected_completion_at: Optional[datetime] = None
