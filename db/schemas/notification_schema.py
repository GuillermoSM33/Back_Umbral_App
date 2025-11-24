from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class NotificationBase(BaseModel):
    title: str
    body: str
    user_id: Optional[int] = None
    is_request: bool = False
    event_id: Optional[int] = None
    requested_by: Optional[int] = None

class NotificationCreate(NotificationBase):
    pass

class NotificationUpdate(BaseModel):
    read: Optional[bool] = None
    handled: Optional[bool] = None
    title: Optional[str] = None
    body: Optional[str] = None

class NotificationOut(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    read: bool
    user_id: Optional[int]
    is_request: bool
    handled: bool
    handled_by: Optional[int]
    event_id: Optional[int]
    requested_by: Optional[int]

    class Config:
        from_attributes = True
