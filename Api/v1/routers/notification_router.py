from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import ProgrammingError
from db.db import get_db
from db.models.notification_model import NotificationModel
from core.security import get_current_user

router = APIRouter()


@router.post("/send")
def send_notification(title: str, body: str, user_id: int | None = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # For now any authenticated user can send; in future restrict to admins
    n = NotificationModel(title=title, body=body, user_id=user_id)
    db.add(n)
    try:
        db.commit()
    except ProgrammingError:
        # Fallback: if table doesn't exist, create it and retry (useful for tests/dev)
        NotificationModel.__table__.create(bind=db.get_bind(), checkfirst=True)
        db.rollback()
        db.add(n)
        db.commit()
    db.refresh(n)
    return {"id": n.id, "title": n.title, "body": n.body}


@router.get("/")
def list_notifications(limit: int = 20, offset: int = 0, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    q = db.query(NotificationModel).filter((NotificationModel.user_id == None) | (NotificationModel.user_id == current_user.id))
    total = q.count()
    items = q.order_by(NotificationModel.created_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.patch("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    n = db.query(NotificationModel).filter(NotificationModel.id == notification_id).first()
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    if n.user_id is not None and n.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    n.read = True
    db.add(n)
    db.commit()
    return {"id": n.id, "read": True}
