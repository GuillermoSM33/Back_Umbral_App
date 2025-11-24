from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from core.security import get_current_user
from db.models.notification_model import NotificationModel
from db.models.event_model import EventModel
from db.schemas.notification_schema import NotificationCreate, NotificationUpdate, NotificationOut

router = APIRouter()


# ======================================================
# USER - Create notification (optional)
# ======================================================
@router.post("/send", response_model=NotificationOut)
def send_notification(
    payload: NotificationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    notif = NotificationModel(
        title=payload.title,
        body=payload.body,
        user_id=payload.user_id,
        is_request=payload.is_request or False,
        handled=False,
        read=False,
        event_id=payload.event_id,
        requested_by=payload.requested_by
    )

    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


# ======================================================
# USER - List notifications (only own + global)
# ======================================================
@router.get("/user", response_model=list[NotificationOut])
def list_user_notifications(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    q = db.query(NotificationModel)

    # si NO es admin → recibe global + personales
    if not current_user.is_admin:
        q = q.filter(
        (
            (NotificationModel.user_id == None) &
            (NotificationModel.is_request == False)  
        ) |
        (NotificationModel.user_id == current_user.id)
    )

    # si SI es admin → solo personales
    else:
        q = q.filter(NotificationModel.user_id == current_user.id)

    return q.order_by(NotificationModel.created_at.desc()).all()


# ======================================================
# USER - Mark read
# ======================================================
@router.patch("/user/{notification_id}/read")
def mark_as_read(notification_id: int,
                 db: Session = Depends(get_db),
                 current_user=Depends(get_current_user)):

    notif = db.query(NotificationModel).filter(
        NotificationModel.id == notification_id
    ).first()

    if not notif:
        raise HTTPException(404, "Notification not found")

    if notif.user_id is not None and notif.user_id != current_user.id:
        raise HTTPException(403, "Not allowed")

    notif.read = True
    db.commit()
    return {"status": "ok"}

@router.get("/user/unread-count")
def get_unread_notifications_count(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    count = db.query(NotificationModel).filter(
        NotificationModel.user_id == current_user.id,
        NotificationModel.read == False
    ).count()
    
    return {"count": count}

# ======================================================
# USER - Request event review
# =====================================================
 
@router.post("/event/{event_id}/request-review")
def request_event_review(event_id: int,
                         db: Session = Depends(get_db),
                         current_user=Depends(get_current_user)):

    ev = db.query(EventModel).filter(EventModel.id == event_id).first()
    if not ev:
        raise HTTPException(404, "Event not found")

    # VERIFICAR si ya existe una solicitud PENDIENTE del mismo usuario para este evento
    existing_request = db.query(NotificationModel).filter(
        NotificationModel.event_id == event_id,
        NotificationModel.requested_by == current_user.id,
        NotificationModel.is_request == True,
        NotificationModel.handled == False  # Solo verificamos las no manejadas
    ).first()

    if existing_request:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya tienes una solicitud pendiente para este evento"
        )

    notif = NotificationModel(
        title="Revisión requerida",
        body=f"El usuario {current_user.username} solicita revisión del evento '{ev.title}'",
        user_id=None,
        is_request=True,
        event_id=event_id,
        requested_by=current_user.id
    )

    db.add(notif)
    db.commit()
    db.refresh(notif)
    return {"status": "sent", "id": notif.id}

# ======================================================
# ADMIN - List pending requests
# ======================================================
@router.get("/admin/requests", response_model=list[NotificationOut])
def list_pending_requests(db: Session = Depends(get_db),
                          current_user=Depends(get_current_user)):

    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    reqs = db.query(NotificationModel).filter(
        NotificationModel.is_request == True,
        NotificationModel.handled == False
    ).order_by(NotificationModel.created_at.desc()).all()

    return reqs


# ======================================================
# ADMIN - Approve request
# ======================================================
@router.patch("/admin/{notification_id}/approve")
def approve_request(notification_id: int,
                    db: Session = Depends(get_db),
                    current_user=Depends(get_current_user)):

    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    notif = db.query(NotificationModel).filter(NotificationModel.id == notification_id).first()
    if not notif:
        raise HTTPException(404, "Not found")

    notif.handled = True
    notif.handled_by = current_user.id

    # send confirmation notification
    user_notif = NotificationModel(
        title="Solicitud Aprobada",
        body=f"Tu solicitud del evento '{notif.event.title}' ha sido aprobada",
        user_id=notif.requested_by,
        is_request=False
    )

    db.add(user_notif)
    db.commit()

    return {"status": "approved"}

# ======================================================
# ADMIN - List global notifications (created by admins)
# ======================================================
@router.get("/admin/notifications", response_model=list[NotificationOut])
def list_global_notifications(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    # Solo notificaciones globales (user_id=None) y que no sean solicitudes
    notifications = db.query(NotificationModel).filter(
        NotificationModel.user_id == None,
        NotificationModel.is_request == False
    ).order_by(NotificationModel.created_at.desc()).all()

    return notifications

# ======================================================
# ADMIN - Delete notification
# ======================================================
@router.delete("/admin/{notification_id}")
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    notif = db.query(NotificationModel).filter(NotificationModel.id == notification_id).first()
    if not notif:
        raise HTTPException(404, "Notification not found")

    # Solo permitir eliminar notificaciones globales
    if notif.user_id is not None:
        raise HTTPException(403, "Can only delete global notifications")

    db.delete(notif)
    db.commit()
    return {"status": "deleted"}

# ======================================================
# ADMIN - Update notification
# ======================================================
@router.patch("/admin/{notification_id}", response_model=NotificationOut)
def update_notification(
    notification_id: int,
    payload: NotificationUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    notif = db.query(NotificationModel).filter(NotificationModel.id == notification_id).first()
    if not notif:
        raise HTTPException(404, "Notification not found")

    # Solo permitir editar notificaciones globales
    if notif.user_id is not None:
        raise HTTPException(403, "Can only update global notifications")

    # Actualizar campos
    if payload.title is not None:
        notif.title = payload.title
    if payload.body is not None:
        notif.body = payload.body

    db.commit()
    db.refresh(notif)
    return notif

# ======================================================
# ADMIN - Reject request
# ======================================================
@router.patch("/admin/{notification_id}/reject")
def reject_request(notification_id: int,
                   db: Session = Depends(get_db),
                   current_user=Depends(get_current_user)):

    if not current_user.is_admin:
        raise HTTPException(403, "Admins only")

    notif = db.query(NotificationModel).filter(NotificationModel.id == notification_id).first()
    if not notif:
        raise HTTPException(404, "Not found")

    notif.handled = True
    notif.handled_by = current_user.id

    # send rejection notification
    user_notif = NotificationModel(
        title="Solicitud Rechazada",
        body=f"Tu solicitud del evento '{notif.event.title}' ha sido rechazada",
        user_id=notif.requested_by,
        is_request=False
    )

    db.add(user_notif)
    db.commit()

    return {"status": "rejected"}


@router.get("/admin/requests/count")
def get_pending_requests_count(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admins only")
    
    count = db.query(NotificationModel).filter(
        NotificationModel.is_request == True,
        NotificationModel.handled == False
    ).count()
    
    return {"count": count}

