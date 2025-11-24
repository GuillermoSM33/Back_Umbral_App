from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from db.db import Base

class GuideModel(Base):
    __tablename__ = "guides"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    author = relationship("UserModel", back_populates="guides")

    comments = relationship("CommentModel", back_populates="guide", cascade="all, delete-orphan")
    # users who subscribed to this guide
    # subscriptions = relationship("SubscriptionModel", back_populates="guide", cascade="all, delete-orphan")
