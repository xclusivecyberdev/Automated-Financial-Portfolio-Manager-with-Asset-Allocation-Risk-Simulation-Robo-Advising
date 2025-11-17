"""
Risk assessment database models
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class RiskAssessment(Base):
    """Risk assessment model"""
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Assessment details
    questionnaire_version = Column(String, default="1.0")
    responses = Column(JSON, nullable=False)  # Question ID -> Answer mapping

    # Results
    risk_score = Column(Integer, nullable=False)  # 0-100
    risk_profile = Column(String, nullable=False)  # conservative, balanced, aggressive
    risk_capacity = Column(Integer, nullable=True)  # Financial capacity to take risk
    risk_tolerance = Column(Integer, nullable=True)  # Psychological willingness

    # Recommendations
    recommended_allocation = Column(JSON, nullable=True)
    recommended_strategy = Column(String, nullable=True)

    # Metadata
    time_horizon_years = Column(Integer, nullable=True)
    investment_goals = Column(JSON, nullable=True)
    constraints = Column(JSON, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="risk_assessments")

    def __repr__(self):
        return f"<RiskAssessment(id={self.id}, user_id={self.user_id}, risk_profile={self.risk_profile})>"
