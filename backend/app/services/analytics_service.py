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
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values: List[Optional[float]] = []
    for day in day_range:
        day_sessions = grouped.get(day)
        if not day_sessions:
            values.append(None)
        else:
            values.append(round(sum(s.focus_score for s in day_sessions) / len(day_sessions), 1))
    return {"labels": [d.strftime("%a") for d in day_range], "values": values}


def daily_avg_productivity(sessions: List[StudySession], days: int = 7) -> dict:
    grouped = _group_by_day(sessions)
    day_range = _last_n_days(days)
    values: List[Optional[float]] = []
    for day in day_range:
        day_sessions = grouped.get(day)
        if not day_sessions:
            values.append(None)
        else:
            scores = [
                compute_productivity_score(s.focus_score, session_distraction_count(s))
                for s in day_sessions
            ]
            values.append(round(sum(scores) / len(scores), 1))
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
    if not sessions:
        return {
            "total_distractions": 0,
            "average_per_session": 0.0,
            "sessions_logged": 0,
            "distraction_free_sessions": 0,
        }

    total = sum(session_distraction_count(s) for s in sessions)
    return {
        "total_distractions": total,
        "average_per_session": round(total / len(sessions), 2),
        "sessions_logged": len(sessions),
        "distraction_free_sessions": sum(
            1 for s in sessions if session_distraction_count(s) == 0
        ),
    }
