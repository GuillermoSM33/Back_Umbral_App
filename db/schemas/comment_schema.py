from pydantic import BaseModel
from datetime import datetime

class UserMiniOut(BaseModel):
    id: int
    username: str

    model_config = {"from_attributes": True}

class CommentCreate(BaseModel):
    content: str

class CommentUpdate(BaseModel):
    content: str

class CommentOut(BaseModel):
    id: int
    content: str
    created_at: datetime
    user_id: int
    guide_id: int
    user: UserMiniOut   

    model_config = {"from_attributes": True}
