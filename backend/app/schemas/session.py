"""
Request/response schemas for study sessions.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SessionCreate(BaseModel):
    duration: int
    distractions: int
    focus_score: int
    monitoring_enabled: bool = False
    monitoring_available: bool = False
    face_detected: Optional[bool] = None
    emotion: Optional[str] = None
    focus_state: Optional[str] = None
    monitor_focus_score: Optional[float] = None
    monitor_distraction_count: Optional[int] = None
    total_distraction_time: Optional[float] = None
    total_monitored_time: Optional[float] = None


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    duration: int
    distractions: int
    focus_score: int
    monitoring_enabled: bool = False
    monitoring_available: bool = False
    face_detected: Optional[bool] = None
    emotion: Optional[str] = None
    focus_state: Optional[str] = None
    monitor_focus_score: Optional[float] = None
    monitor_distraction_count: Optional[int] = None
    total_distraction_time: Optional[float] = None
    total_monitored_time: Optional[float] = None
    created_at: datetime
