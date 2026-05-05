from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class MatchMethod(str, Enum):
    exact_thesaurus = "exact_thesaurus"
    semantic_ai = "semantic_ai"
    combined = "combined"
    unmatched = "unmatched"


class AlternativeCategory(BaseModel):
    category: str
    score: float = Field(ge=0, le=100)


class CategoryResult(BaseModel):
    category: str
    confidence: float = Field(ge=0, le=100)
    method: MatchMethod
    reasoning: str
    alternatives: list[AlternativeCategory] = []
    flag_for_review: bool = False
    thesaurus_hits: int = 0


class DocumentRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Raw document text to categorize")
    confidence_threshold: float = Field(
        default=60.0, ge=0, le=100,
        description="Below this confidence, result is flagged for review"
    )


class DocumentResponse(BaseModel):
    success: bool
    filename: Optional[str] = None
    extracted_text_preview: Optional[str] = None
    char_count: int = 0
    page_count: Optional[int] = None
    result: Optional[CategoryResult] = None
    error: Optional[str] = None


class ThesaurusEntry(BaseModel):
    canonical: str
    synonyms: list[str]
    description: Optional[str] = None


class ThesaurusUpdateRequest(BaseModel):
    entries: list[ThesaurusEntry]
