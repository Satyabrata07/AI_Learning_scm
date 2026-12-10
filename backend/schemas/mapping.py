
from pydantic import BaseModel
from typing import Optional, List


class MappingApprovalRequest(BaseModel):
    source_column: str
    target_column: Optional[str] = None
    source_sheet: str
    target_sheet: str
    confidence_score: float
    confidence_level: str
    status: str
    reasons: List[str] = []


class MappingResponse(BaseModel):
    id: int
    source_column: str
    target_column: Optional[str]
    source_sheet: str
    target_sheet: str
    confidence_score: float
    confidence_level: str
    status: str

    class Config:
        from_attributes = True
