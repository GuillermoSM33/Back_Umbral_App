from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CommentCreate(BaseModel):
    content: str


class CommentOut(BaseModel):
    id: int
    content: str
    created_at: datetime
    user_id: int

    model_config = {"from_attributes": True}


class GuideOut(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime
    author_id: int
    comments: Optional[List[CommentOut]] = []

    model_config = {"from_attributes": True}


class GuideCreate(BaseModel):
    title: str
    content: str

    model_config = {"from_attributes": True}


class GuideUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

    model_config = {"from_attributes": True}


class PreviewRequest(BaseModel):
    tone: Optional[str] = None
    level: Optional[str] = None


class PreviewResponse(BaseModel):
    summary: str
    tips: List[str]
    improved_content: str


class GuideVersionOut(BaseModel):
    id: int
    guide_id: int
    title: Optional[str]
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
