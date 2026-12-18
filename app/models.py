from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ProductSpec(BaseModel):
    part_id: str = Field(..., min_length=2, description="Unique part identifier")
    component_name: str = Field(..., min_length=2, description="Name of the component")
    material: Optional[str] = Field(default=None, description="Material composition")
    dimensions: Optional[str] = Field(default=None, description="Physical dimensions")
    compatible_models: List[str] = Field(default_factory=list, description="Compatible machine models")
    service_interval_hours: Optional[int] = Field(default=None, ge=0, description="Recommended service interval in hours")

    @field_validator("part_id", "component_name")
    @classmethod
    def strip_required(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class ExtractionResult(BaseModel):
    spec: ProductSpec
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    needs_review: bool = Field(default=False)
    validation_warnings: List[str] = Field(default_factory=list)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int = Field(default=3, ge=1, le=10)
