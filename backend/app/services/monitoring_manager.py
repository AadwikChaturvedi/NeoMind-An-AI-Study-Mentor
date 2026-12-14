"""Application-level access to the reusable Emotion_Detector monitor."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
project_root_string = str(PROJECT_ROOT)
if project_root_string not in sys.path:
    sys.path.insert(0, project_root_string)

from Emotion_Detector.monitoring import MonitoringService  # noqa: E402

_monitor = MonitoringService()


def start_monitoring() -> bool:
    return _monitor.start_monitoring()


def stop_monitoring() -> None:
    _monitor.stop_monitoring()


def get_monitoring_status() -> dict:
    status = _monitor.get_status()
    status["is_running"] = _monitor.is_monitoring()
    return status


def get_preview_frame() -> bytes | None:
    return _monitor.get_preview_frame()


def is_monitoring() -> bool:
    return _monitor.is_monitoring()
