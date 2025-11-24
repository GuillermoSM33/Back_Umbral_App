from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from db.models.stats_model import PlayerStats
from db.models.user_model import UserModel
from db.schemas.stats_schema import PlayerStatsOut
from core.security import get_current_user

router = APIRouter()

@router.get("/rankings")
def rankings(limit: int = 10, db: Session = Depends(get_db)):
	rows = (
		db.query(PlayerStats)
		.order_by(PlayerStats.experience.desc())
		.limit(limit)
		.all()
	)
	result = []
	for s in rows:
		user = db.query(UserModel).filter(UserModel.id == s.user_id).first()
		result.append({"user_id": s.user_id, "username": user.username if user else None, "experience": s.experience, "victories": s.victories})
	return result

@router.get("/{user_id}", response_model=PlayerStatsOut)
def get_stats(user_id: int, db: Session = Depends(get_db)):
    stats = db.query(PlayerStats).filter(PlayerStats.user_id == user_id).first()

    # Crear stats si no existen
    if not stats:
        stats = PlayerStats(
            user_id=user_id,
            level=1,
            experience=0.0,
            victories=0,
            defeats=0,
            boss_defeated=False
        )
        db.add(stats)
        db.commit()
        db.refresh(stats)

    return stats



@router.post("/{user_id}/defeat_boss")
def defeat_boss(user_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and (not current_user.role or current_user.role.name != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    stats = db.query(PlayerStats).filter(PlayerStats.user_id == user_id).first()

    # Si no hay stats, crearlas vacías
    if not stats:
        stats = PlayerStats(
            user_id=user_id,
            level=1,
            experience=0.0,
            victories=0,
            defeats=0,
            boss_defeated=False
        )
        db.add(stats)
        db.commit()
        db.refresh(stats)

    # Lógica de derrota del jefe
    stats.boss_defeated = True
    stats.victories = (stats.victories or 0) + 1
    stats.experience = (stats.experience or 0.0) + 100.0

    db.commit()
    return {"message": "boss defeated", "user_id": user_id}

