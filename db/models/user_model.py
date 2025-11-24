from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from db.db import Base

class RoleModel(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(200), nullable=True)

    users = relationship("UserModel", back_populates="role")

class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    role = relationship("RoleModel", back_populates="users")

    stats = relationship("PlayerStats", back_populates="user", cascade="all, delete-orphan")
    guides = relationship("GuideModel", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("CommentModel", back_populates="user", cascade="all, delete-orphan")
    # Subscriptions: guides this user follows
    # subscriptions = relationship("SubscriptionModel", back_populates="user", cascade="all, delete-orphan")

    @property
    def is_admin(self):
        return self.role and self.role.name.lower() == "admin"
    def notify_on_feedback(self) -> bool:
        """Return whether user wants notifications for feedback. Default True.

        NOTE: This is a convenience property so we don't require a DB migration for a
        notification preference column right now. If you want a persisted preference,
        add a Column(Boolean) and a migration.
        """
        return True
