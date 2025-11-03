from pydantic import BaseModel, EmailStr
from pydantic import ConfigDict
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
	username: str
	email: EmailStr
	password: str


class UserOut(BaseModel):
	id: int
	username: str
	email: EmailStr
	role: Optional[str]
	created_at: Optional[datetime]

	model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
	access_token: str
	token_type: str = "bearer"


class TokenData(BaseModel):
	user_id: Optional[int] = None
	role: Optional[str] = None

