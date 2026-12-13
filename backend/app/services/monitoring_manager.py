"""Application-level access to the reusable Emotion_Detector monitor.

The monitor object is created when the API module is imported, but the
webcam is NOT opened until start_monitoring() is explicitly called.
"""

from pathlib import Path
import sys

# Make the project root importable whether Uvicorn is launched from the
# repository root or from backend/ with --app-dir backend.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
project_root_string = str(PROJECT_ROOT)
if project_root_string not in sys.path:
    sys.path.insert(0, project_root_string)

from Emotion_Detector.monitoring import MonitoringService  # noqa: E402

# One shared monitor for this FastAPI process. Construction does not open
# the webcam; MonitoringService opens it inside its worker thread on start.
_monitor = MonitoringService()


def start_monitoring() -> bool:
    """Request webcam monitoring to start in the service's worker thread."""
    return _monitor.start_monitoring()


def stop_monitoring() -> None:
    """Stop the monitoring worker and release the webcam."""
    _monitor.stop_monitoring()


def get_monitoring_status() -> dict:
    """Return a snapshot of the latest monitoring metrics."""
    return _monitor.get_status()


def get_preview_frame() -> bytes | None:
    """Return the latest JPEG frame from the active monitoring session."""
    return _monitor.get_preview_frame()


def is_monitoring() -> bool:
    """Return whether the monitoring worker is currently running."""
    return _monitor.is_monitoring()
