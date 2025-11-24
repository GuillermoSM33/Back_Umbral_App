from sqlalchemy import Column, Integer, DateTime, ForeignKey
from datetime import datetime
from sqlalchemy.orm import relationship
from db.db import Base


class SubscriptionModel(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    guide_id = Column(Integer, ForeignKey("guides.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # user = relationship("UserModel", back_populates="subscriptions")
    # guide = relationship("GuideModel", back_populates="subscriptions")
