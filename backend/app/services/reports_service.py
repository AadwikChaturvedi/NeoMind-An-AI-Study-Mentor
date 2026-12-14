"""
services/reports_service.py
------------------------------
Computes the overall summary numbers shown on the Reports page, and
builds the downloadable PDF from that same summary.

Unlike analytics_service.py (day-by-day trend series for charts), this
produces a small set of all-time / this-week totals. Reuses
compute_productivity_score from analytics_service.py so that formula
lives in exactly one place across the whole app.
"""

from datetime import date, datetime, timedelta, timezone
from typing import List

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.models.study_session import StudySession
from app.services.analytics_service import compute_productivity_score, session_distraction_count


def _utcnow_naive() -> datetime:
    """Current UTC time as a naive datetime (no tzinfo). Replaces the
    deprecated datetime.utcnow() — SQLite/SQLAlchemy returns naive
    datetimes for created_at, so this keeps both sides of any comparison
    naive rather than mixing naive and aware (which raises a TypeError)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def compute_current_streak(sessions: List[StudySession]) -> int:
    """Consecutive days (ending today) with at least one session.

    If today has no session yet, counts from yesterday instead — so the
    streak doesn't look "broken" before today is even over."""
    if not sessions:
        return 0

    study_dates = {s.created_at.date() for s in sessions if s.created_at}
    today = date.today()
    day = today if today in study_dates else today - timedelta(days=1)

    streak = 0
    while day in study_dates:
        streak += 1
        day -= timedelta(days=1)
    return streak


def compute_report_summary(sessions: List[StudySession]) -> dict:
    if not sessions:
        return {
            "total_study_hours": 0.0,
            "average_focus_score": 0.0,
            "distractions_this_week": 0,
            "average_productivity_score": 0.0,
            "sessions_logged": 0,
            "current_streak_days": 0,
        }

    total_minutes = sum(s.duration for s in sessions)
    avg_focus = sum(s.focus_score for s in sessions) / len(sessions)

    week_ago = _utcnow_naive() - timedelta(days=7)
    distractions_this_week = sum(
        session_distraction_count(s) for s in sessions if s.created_at and s.created_at >= week_ago
    )

    avg_productivity = sum(
        compute_productivity_score(s.focus_score, session_distraction_count(s)) for s in sessions
    ) / len(sessions)

    return {
        "total_study_hours": round(total_minutes / 60, 2),
        "average_focus_score": round(avg_focus, 1),
        "distractions_this_week": distractions_this_week,
        "average_productivity_score": round(avg_productivity, 1),
        "sessions_logged": len(sessions),
        "current_streak_days": compute_current_streak(sessions),
    }


def generate_report_pdf(summary: dict) -> bytes:
    """Builds a simple one-page PDF from the summary dict. Kept
    deliberately plain (no charts/images) — just a clean, printable
    snapshot of the same numbers shown on the page."""
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(20, 20, 30)
    pdf.cell(0, 12, "NeoMind AI - Study Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(120, 120, 130)
    pdf.cell(
        0, 8,
        f"Generated {_utcnow_naive().strftime('%B %d, %Y')}",
        new_x=XPos.LMARGIN, new_y=YPos.NEXT,
    )
    pdf.ln(8)

    rows = [
        ("Total study hours", f"{summary['total_study_hours']} h"),
        ("Average focus score", f"{summary['average_focus_score']} / 100"),
        ("Distractions this week", str(summary["distractions_this_week"])),
        ("Average productivity score", f"{summary['average_productivity_score']} / 100"),
        ("Sessions logged", str(summary["sessions_logged"])),
        ("Current streak", f"{summary['current_streak_days']} days"),
    ]

    for label, value in rows:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(20, 20, 30)
        pdf.cell(90, 10, label, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 13)
        pdf.cell(0, 10, value, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(140, 140, 150)
    pdf.multi_cell(
        0, 6,
        "Productivity score is a derived metric (focus score adjusted for "
        "distractions), not a value stored directly in the database.",
    )

    return bytes(pdf.output())
