from typing import Any
from pydantic import BaseModel, Field


class AgentTrace(BaseModel):
    agent: str
    task: str
    status: str
    input_summary: dict[str, Any] = Field(default_factory=dict)
    output_summary: dict[str, Any] = Field(default_factory=dict)
    duration_ms: float = 0
    errors: list[str] = Field(default_factory=list)
