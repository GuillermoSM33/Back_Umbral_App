from sqlalchemy import Column, String, DateTime, Text
from datetime import datetime
from db.db import Base


class JobModel(Base):
    __tablename__ = "jobs"

    id = Column(String(64), primary_key=True, index=True)
    type = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="pending")
    result = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
