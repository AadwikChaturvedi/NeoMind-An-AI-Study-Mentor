"""
services/analytics_service.py
--------------------------------
Turns raw StudySession rows into the aggregated series and stats the
Analytics page displays. AI monitor counts take priority for monitored
sessions; legacy manual counts remain supported for older sessions.
"""

from collections import defaultdict
from datetime import date, timedelta
from typing import List, Optional

from app.models.study_session import StudySession

PRODUCTIVITY_DISTRACTION_PENALTY = 3  # points subtracted per distraction


def session_distraction_count(session: StudySession) -> int:
    """Return the AI count for monitored sessions, otherwise the legacy count."""
    if session.monitoring_enabled and session.monitor_distraction_count is not None:
        return max(0, int(session.monitor_distraction_count))
    return max(0, int(session.distractions or 0))


def session_focus_score(session: StudySession) -> Optional[float]:
    """Prefer a real monitoring score; retain legacy focus for unmonitored sessions."""
    if session.monitoring_enabled:
        if session.monitor_focus_score is None:
            return None
        return max(0.0, min(100.0, float(session.monitor_focus_score)))
    if session.focus_score is None:
        return None
    return max(0.0, min(100.0, float(session.focus_score)))


def compute_productivity_score(focus_score: float, distractions: int) -> float:
    score = focus_score - (distractions * PRODUCTIVITY_DISTRACTION_PENALTY)
    return max(0.0, min(100.0, score))


def _last_n_days(n: int = 7) -> List[date]:
    today = date.today()
    return [today - timedelta(days=offset) for offset in range(n - 1, -1, -1)]


def _group_by_day(sessions: List[StudySession]) -> dict:
    grouped = defaultdict(list)
    for session in sessions:
        if session.created_at:
            grouped[session.created_at.date()].append(session)
    return grouped


def daily_study_hours(sessions: List[StudySession], days: int = 7) -> dict:
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values = [
        round(sum(s.duration for s in grouped.get(day, [])) / 60, 2)
        for day in day_range
    ]
    return {"labels": [d.strftime("%a") for d in day_range], "values": values}


def daily_avg_focus(sessions: List[StudySession], days: int = 7) -> dict:
    """Daily focus trend using monitoring scores when present and legacy scores otherwise."""
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values: List[Optional[float]] = []
    for day in day_range:
        scores = [
            score for session in grouped.get(day, [])
            if (score := session_focus_score(session)) is not None
        ]
        values.append(round(sum(scores) / len(scores), 1) if scores else None)
    return {"labels": [d.strftime("%a") for d in day_range], "values": values}


def daily_avg_productivity(sessions: List[StudySession], days: int = 7) -> dict:
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values: List[Optional[float]] = []
    for day in day_range:
        day_sessions = grouped.get(day, [])
        scores = []
        for session in day_sessions:
            focus_score = session_focus_score(session)
            if focus_score is not None:
                scores.append(
                    compute_productivity_score(focus_score, session_distraction_count(session))
                )
        values.append(round(sum(scores) / len(scores), 1) if scores else None)
    return {"labels": [d.strftime("%a") for d in day_range], "values": values}


def daily_distractions(sessions: List[StudySession], days: int = 7) -> dict:
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values = [
        sum(session_distraction_count(s) for s in grouped.get(day, []))
        for day in day_range
    ]
    return {"labels": [d.strftime("%a") for d in day_range], "values": values}


def distraction_stats(sessions: List[StudySession]) -> dict:
    total = sum(session_distraction_count(s) for s in sessions)
    monitored_focus_scores = [
        float(s.monitor_focus_score)
        for s in sessions
        if s.monitoring_enabled and s.monitor_focus_score is not None
    ]
    distraction_durations = [
        float(s.total_distraction_time)
        for s in sessions
        if s.monitoring_enabled and s.total_distraction_time is not None
    ]

    return {
        "total_distractions": total,
        "average_per_session": round(total / len(sessions), 2) if sessions else 0.0,
        "sessions_logged": len(sessions),
        "distraction_free_sessions": sum(
            1 for s in sessions if session_distraction_count(s) == 0
        ),
        "average_focus_score": (
            round(sum(monitored_focus_scores) / len(monitored_focus_scores), 1)
            if monitored_focus_scores else None
        ),
        "total_distraction_duration": (
            round(sum(distraction_durations), 1) if distraction_durations else None
        ),
        "monitoring_sessions": len(monitored_focus_scores),
    }
