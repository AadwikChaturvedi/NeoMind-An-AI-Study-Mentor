"""API routes for explicitly controlled focus monitoring."""

from fastapi import APIRouter, HTTPException

from app.services import monitoring_manager

router = APIRouter(prefix="/monitor", tags=["Monitoring"])


@router.post("/start")
def start_monitoring():
    """Start the webcam monitor on an explicit API request."""
    try:
        monitoring_manager.start_monitoring()
        return {
            "message": "Monitoring start requested.",
            "status": monitoring_manager.get_monitoring_status(),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to start monitoring: {exc}",
        ) from exc


@router.post("/stop")
def stop_monitoring():
    """Stop monitoring and release the webcam."""
    try:
        monitoring_manager.stop_monitoring()
        return {
            "message": "Monitoring stopped.",
            "status": monitoring_manager.get_monitoring_status(),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to stop monitoring: {exc}",
        ) from exc


@router.get("/status")
def get_monitoring_status():
    """Return the latest face, emotion and focus metrics."""
    return monitoring_manager.get_monitoring_status()
