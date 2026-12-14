"""
CRUD-style endpoints for study sessions:
  POST /sessions - save a new session
  GET  /sessions - list saved sessions
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.study_session import StudySession
from app.schemas.session import SessionCreate, SessionOut

router = APIRouter(tags=["Sessions"])


@router.post("/sessions", response_model=SessionOut)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    session = StudySession(**payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return SessionOut(
        id=session.id,
        duration=round(session.duration),
        distractions=session.distractions,
        focus_score=round(session.focus_score),
        monitoring_enabled=session.monitoring_enabled,
        monitoring_available=session.monitoring_available,
        face_detected=session.face_detected,
        emotion=session.emotion,
        focus_state=session.focus_state,
        monitor_focus_score=session.monitor_focus_score,
        monitor_distraction_count=session.monitor_distraction_count,
        total_distraction_time=session.total_distraction_time,
        total_monitored_time=session.total_monitored_time,
        created_at=session.created_at,
    )


@router.get("/sessions", response_model=List[SessionOut])
def list_sessions(db: Session = Depends(get_db)):
    sessions = db.query(StudySession).order_by(StudySession.created_at.desc()).all()
    return [
        SessionOut(
            id=s.id,
            duration=round(s.duration),
            distractions=s.distractions,
            focus_score=round(s.focus_score),
            monitoring_enabled=s.monitoring_enabled,
            monitoring_available=s.monitoring_available,
            face_detected=s.face_detected,
            emotion=s.emotion,
            focus_state=s.focus_state,
            monitor_focus_score=s.monitor_focus_score,
            monitor_distraction_count=s.monitor_distraction_count,
            total_distraction_time=s.total_distraction_time,
            total_monitored_time=s.total_monitored_time,
            created_at=s.created_at,
        )
        for s in sessions
    ]
