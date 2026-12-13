"""
SQLAlchemy model for saved study sessions.
"""
from sqlalchemy import Column, Integer, Float, DateTime, Boolean, String
from sqlalchemy.sql import func

from app.database import Base


class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(Integer, primary_key=True, index=True)
    duration = Column(Float, nullable=False)  # study duration in minutes
    distractions = Column(Integer, default=0)  # manually logged distractions
    focus_score = Column(Float, default=0.0)  # existing timer estimate, 0-100

    # Optional AI monitoring metrics. Normal timer sessions leave these empty.
    monitoring_enabled = Column(Boolean, default=False, nullable=False)
    monitoring_available = Column(Boolean, default=False, nullable=False)
    face_detected = Column(Boolean, nullable=True)
    emotion = Column(String, nullable=True)
    focus_state = Column(String, nullable=True)
    monitor_focus_score = Column(Float, nullable=True)
    monitor_distraction_count = Column(Integer, nullable=True)
    total_distraction_time = Column(Float, nullable=True)
    total_monitored_time = Column(Float, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
