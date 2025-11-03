from pydantic import BaseModel
from typing import Optional


class PlayerStatsOut(BaseModel):
    id: int
    user_id: int
    level: int
    experience: float
    victories: int
    defeats: int
    boss_defeated: bool

    model_config = {"from_attributes": True}
