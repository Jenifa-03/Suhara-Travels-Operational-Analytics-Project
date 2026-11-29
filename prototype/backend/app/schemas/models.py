from typing import Literal, Optional
from pydantic import BaseModel, Field

class ScenarioRequest(BaseModel):
    recommendation_id: str = Field(min_length=3, max_length=120)
    action: Optional[str] = Field(default=None, max_length=60)
    demand_lift: Optional[float] = Field(default=None, ge=0, le=0.5, description="custom assumption, fraction")
    cancellation_reduction: Optional[float] = Field(default=None, ge=0, le=0.5, description="custom assumption, fraction")

class ExplainRequest(BaseModel):
    question: Optional[str] = Field(default=None, max_length=300)

class DecisionRequest(BaseModel):
    recommendation_id: str = Field(min_length=3, max_length=120)
    decision: Literal["accepted", "dismissed"]
    note: Optional[str] = Field(default=None, max_length=300)
