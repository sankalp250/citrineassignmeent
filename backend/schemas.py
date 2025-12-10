from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str
    source_type: str
    source: str
    content: str


class DocumentRead(BaseModel):
    id: int
    title: str
    source_type: str
    source: str
    created_at: datetime

    class Config:
        from_attributes = True


class QARequest(BaseModel):
    question: str = Field(..., min_length=3)
    document_id: Optional[int] = None
    mode: str = Field("dialogue", description="dialogue or summary")


class QAResponse(BaseModel):
    answer: str
    teacher_turn: str
    student_turn: str
    document_id: Optional[int] = None


class VideoSummaryRequest(BaseModel):
    document_id: Optional[int] = None
    prompt: str = "Provide a concise video-friendly summary with tips."


class VideoSummaryResponse(BaseModel):
    title: str
    bullets: list[str]

