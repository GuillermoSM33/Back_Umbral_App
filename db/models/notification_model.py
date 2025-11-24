from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from datetime import datetime
from sqlalchemy.orm import relationship
from db.db import Base

class NotificationModel(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    # null => GLOBAL
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    title = Column(String(200), nullable=False)
    body = Column(String(1000), nullable=False)

    # for users
    read = Column(Boolean, default=False)

    # for event/guide approval logic
    is_request = Column(Boolean, nullable=False, default=False, server_default="false")
    handled = Column(Boolean, nullable=False, default=False, server_default="false")
    handled_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # optional link
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserModel", foreign_keys=[user_id])
    handler = relationship("UserModel", foreign_keys=[handled_by])
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    requester = relationship("UserModel", foreign_keys=[requested_by])
    event = relationship("EventModel", backref="notifications")
