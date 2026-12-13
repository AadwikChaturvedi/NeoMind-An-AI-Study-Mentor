"""API routes for explicitly controlled focus monitoring."""

import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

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


def _preview_stream():
    """Yield the latest JPEG frames as an MJPEG stream."""
    while monitoring_manager.is_monitoring():
        frame = monitoring_manager.get_preview_frame()
        if frame is None:
            time.sleep(0.1)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame
            + b"\r\n"
        )
        time.sleep(0.1)


@router.get("/preview")
def webcam_preview():
    """Show a live preview from the camera already used by the monitor."""
    if not monitoring_manager.is_monitoring():
        raise HTTPException(
            status_code=409,
            detail="Start monitoring first using POST /monitor/start.",
        )

    if monitoring_manager.get_preview_frame() is None:
        raise HTTPException(
            status_code=409,
            detail="The camera is starting. Wait a moment, then open this endpoint again.",
        )

    return StreamingResponse(
        _preview_stream(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
    )
