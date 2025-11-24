# user_admin_router.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from db.models.user_model import UserModel
from db.models.user_model import RoleModel
from core.security import get_current_user
from core.security import get_password_hash
from db.models.stats_model import PlayerStats

router = APIRouter()

@router.get("/")
def list_users(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Solo admin
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    users = db.query(UserModel).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "role": u.role.name,
            "is_active": u.is_active,
            "created_at": u.created_at,
        }
        for u in users
    ]

@router.patch("/{user_id}")
def update_user(user_id: int, payload: dict, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Campos permitidos
    if "username" in payload:
        user.username = payload["username"]
    if "email" in payload:
        user.email = payload["email"]
    if "password" in payload:
        user.password_hash = get_password_hash(payload["password"])
    if "role" in payload:
        role = db.query(RoleModel).filter(RoleModel.name == payload["role"]).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role")
        user.role = role

    db.add(user)
    db.commit()
    db.refresh(user)

    return {"message": "updated"}

@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()
    return {"detail": "User deleted"}
@router.post("/{user_id}/reset_stats")
def reset_stats(
    user_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    # Solo admin
    if not current_user.role or current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    stats = db.query(PlayerStats).filter(PlayerStats.user_id == user_id).first()

    # Si no existen, crearlos vacíos
    if not stats:
        stats = PlayerStats(user_id=user_id)
        db.add(stats)
    else:
        stats.level = 1
        stats.experience = 0.0
        stats.victories = 0
        stats.defeats = 0
        stats.boss_defeated = False

    db.commit()
    db.refresh(stats)

    return {"message": "stats reset", "user_id": user_id}

@router.get("/rankings")
def admin_rankings(limit: int = 10, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    rows = (
        db.query(PlayerStats)
        .order_by(PlayerStats.experience.desc())
        .limit(limit)
        .all()
    )

    result = []
    for s in rows:
        user = db.query(UserModel).filter(UserModel.id == s.user_id).first()
        result.append({
            "user_id": s.user_id,
            "username": user.username if user else None,
            "experience": s.experience,
            "victories": s.victories
        })

    return result

@router.get("/{user_id}/stats")
def admin_get_stats(user_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    stats = db.query(PlayerStats).filter(PlayerStats.user_id == user_id).first()

    if not stats:
        return {
            "level": 1,
            "experience": 0.0,
            "victories": 0,
            "defeats": 0,
            "boss_defeated": False
        }

    return stats

@router.get("/count")
def get_users_count(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(403, "Admin only")
    count = db.query(UserModel).count()
    return {"count": count}