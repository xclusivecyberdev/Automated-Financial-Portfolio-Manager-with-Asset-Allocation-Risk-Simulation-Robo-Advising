"""
Audit log database models
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class AuditLog(Base):
    """Audit log model for tracking all user actions"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Action details
    action = Column(String, nullable=False, index=True)
    entity_type = Column(String, nullable=True)  # portfolio, user, transaction
    entity_id = Column(Integer, nullable=True)

    # Request details
    method = Column(String, nullable=True)  # GET, POST, PUT, DELETE
    endpoint = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)

    # Data
    request_data = Column(JSON, nullable=True)
    response_data = Column(JSON, nullable=True)
    changes = Column(JSON, nullable=True)  # Before/after for updates

    # Status
    status_code = Column(Integer, nullable=True)
    success = Column(Boolean, default=True)
    error_message = Column(String, nullable=True)

    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog(id={self.id}, action={self.action}, user_id={self.user_id})>"
