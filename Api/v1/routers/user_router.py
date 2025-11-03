from fastapi import APIRouter, Depends
from core.security import get_current_user
from pydantic import BaseModel
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from core.security import get_password_hash

router = APIRouter()


class UserUpdate(BaseModel):
	username: str | None = None
	email: str | None = None
	password: str | None = None


@router.get("/me")
def read_current_user(current_user=Depends(get_current_user)):
	return {
		"id": current_user.id,
		"username": current_user.username,
		"email": current_user.email,
		"role": current_user.role.name if current_user.role else None,
	}


@router.patch("/me")
def update_current_user(payload: UserUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	updated = False
	if payload.username:
		current_user.username = payload.username
		updated = True
	if payload.email:
		current_user.email = payload.email
		updated = True
	if payload.password:
		current_user.password_hash = get_password_hash(payload.password)
		updated = True
	if not updated:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
	db.add(current_user)
	db.commit()
	db.refresh(current_user)
	return {"message": "updated", "user": {"id": current_user.id, "username": current_user.username, "email": current_user.email}}
