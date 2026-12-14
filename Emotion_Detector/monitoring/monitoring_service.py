"""Reusable, thread-safe webcam monitoring service."""
from __future__ import annotations

import threading
from collections import Counter, deque
from pathlib import Path
from typing import Any

DEFAULT_CAMERA_INDEX = 0
DEFAULT_MIN_FACE = 40
DEFAULT_DISTRACTION_THRESHOLD = 3.0


def _empty_status() -> dict[str, Any]:
    return {
        "camera_available": False,
        "face_detected": False,
        "emotion": "unknown",
        "focus_state": "unknown",
        "focus_score": 0.0,
        "distraction_count": 0,
        "total_distraction_time": 0.0,
        "total_monitored_time": 0.0,
    }


class MonitoringService:
    """Owns one monitoring session; webcam access starts only on request."""

    def __init__(
        self,
        camera_index: int = DEFAULT_CAMERA_INDEX,
        model_path: str | Path | None = None,
        min_face_size: int = DEFAULT_MIN_FACE,
        distraction_threshold: float = DEFAULT_DISTRACTION_THRESHOLD,
        camera_backend: int | None = None,
    ) -> None:
        if distraction_threshold <= 0:
            raise ValueError("distraction_threshold must be greater than zero")
        if min_face_size <= 0:
            raise ValueError("min_face_size must be greater than zero")

        self.camera_index = camera_index
        self.model_path = Path(model_path) if model_path is not None else None
        self.min_face_size = min_face_size
        self.distraction_threshold = distraction_threshold
        self.camera_backend = camera_backend

        self._lock = threading.RLock()
        self._resource_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._camera = None
        self._status = _empty_status()
        self._last_error: str | None = None
        self._preview_frame: bytes | None = None

    def start_monitoring(self) -> bool:
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return True
            self._stop_event.clear()
            self._status = _empty_status()
            self._last_error = None
            self._preview_frame = None
            self._worker = threading.Thread(
                target=self._monitor_loop,
                name="NeoMindMonitoring",
                daemon=True,
            )
            self._worker.start()
            return True

    def stop_monitoring(self) -> None:
        self._stop_event.set()
        worker = self._worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=3.0)

        if worker is not None and worker.is_alive():
            # Do not hold the resource lock while releasing the camera.
            # The worker reads frames outside this lock, so release() can
            # interrupt a blocked read instead of waiting behind it.
            with self._resource_lock:
                camera = self._camera
                self._camera = None
            if camera is not None:
                try:
                    camera.release()
                except Exception:
                    pass
            worker.join(timeout=2.0)

        with self._lock:
            if worker is None or not worker.is_alive():
                self._worker = None

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            status = dict(self._status)
            if self._last_error:
                status["error"] = self._last_error
            return status

    def get_preview_frame(self) -> bytes | None:
        with self._lock:
            return self._preview_frame

    def is_monitoring(self) -> bool:
        worker = self._worker
        return worker is not None and worker.is_alive()

    def _set_preview_frame(self, frame: bytes | None) -> None:
        with self._lock:
            self._preview_frame = frame

    def _set_status(self, **changes: Any) -> None:
        with self._lock:
            self._status.update(changes)

    def _set_error(self, message: str) -> None:
        with self._lock:
            self._last_error = message

    def _monitor_loop(self) -> None:
        camera = None
        try:
            import cv2

            try:
                from ..face_detector import crop_face, detect_faces, load_face_detector
                from ..focus_monitor import FocusMonitor
                from ..model import DEFAULT_MODEL_PATH, load_model, preprocess_frame, select_device
            except ImportError:
                from face_detector import crop_face, detect_faces, load_face_detector
                from focus_monitor import FocusMonitor
                from model import DEFAULT_MODEL_PATH, load_model, preprocess_frame, select_device

            camera = (
                cv2.VideoCapture(self.camera_index, self.camera_backend)
                if self.camera_backend is not None
                else cv2.VideoCapture(self.camera_index)
            )
            with self._resource_lock:
                self._camera = camera

            if not camera.isOpened():
                self._set_error(f"Camera {self.camera_index} is unavailable.")
                return

            self._set_status(camera_available=True)

            # Load AI components before opening the camera. This avoids the
            # browser requesting /preview while the camera is open but no
            # frames have been published yet.
            face_detector = load_face_detector()
            focus_monitor = FocusMonitor(distraction_threshold=self.distraction_threshold)

            # Emotion inference is optional; face/focus tracking continues without it.
            model = class_names = img_size = device = torch = None
            try:
                import torch as torch_module
                torch = torch_module
                device = select_device()
                checkpoint = self.model_path or DEFAULT_MODEL_PATH
                model, class_names, img_size = load_model(checkpoint, device)
            except Exception as exc:
                self._set_error(f"Emotion model unavailable: {exc}")

            # A short rolling vote prevents frame-to-frame label flicker.
            emotion_history = deque(maxlen=7)
            stable_emotion = "uncertain"
            minimum_emotion_confidence = 0.60
            minimum_stable_votes = 4

            while not self._stop_event.is_set():
                with self._resource_lock:
                    camera_for_read = self._camera
                if camera_for_read is None:
                    break

                # VideoCapture.read() may block. Never hold _resource_lock
                # across it, otherwise stop_monitoring() cannot release the
                # camera to unblock the worker.
                ok, frame = camera_for_read.read()

                if not ok or frame is None:
                    if not self._stop_event.is_set():
                        self._set_error("Camera stopped returning frames.")
                    break

                # Publish the raw camera frame before inference so the
                # browser preview remains responsive even when the model is slow.
                encoded_ok, encoded_frame = cv2.imencode(
                    ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80]
                )
                if encoded_ok:
                    self._set_preview_frame(encoded_frame.tobytes())

                boxes = detect_faces(
                    frame, face_detector,
                    min_face_size=self.min_face_size,
                    max_faces=1,
                )
                face_detected = bool(boxes)

                if not face_detected:
                    emotion_history.clear()
                    stable_emotion = "unknown"
                elif model is not None:
                    try:
                        face_crop = crop_face(frame, boxes[0])
                        if face_crop is not None and face_crop.size > 0:
                            tensor = preprocess_frame(face_crop, img_size).to(device)
                            with torch.no_grad():
                                logits = model(tensor)
                                probabilities = torch.nn.functional.softmax(logits, dim=1)
                                confidence, index = torch.max(probabilities, dim=1)

                            predicted_emotion = str(class_names[index.item()])
                            if float(confidence.item()) >= minimum_emotion_confidence:
                                emotion_history.append(predicted_emotion)
                            else:
                                emotion_history.append(None)

                            votes = Counter(
                                label for label in emotion_history if label is not None
                            )
                            if votes:
                                candidate, vote_count = votes.most_common(1)[0]
                                if vote_count >= minimum_stable_votes:
                                    stable_emotion = candidate
                            if not votes or max(votes.values()) < minimum_stable_votes:
                                if stable_emotion == "uncertain":
                                    stable_emotion = "uncertain"
                    except Exception as exc:
                        self._set_error(f"Emotion inference failed: {exc}")

                emotion = stable_emotion if face_detected and model is not None else "unknown"
                snapshot = focus_monitor.update(
                    face_detected=face_detected,
                    emotion=emotion if emotion != "unknown" else None,
                )
                self._set_status(
                    face_detected=snapshot["face_detected"],
                    emotion=snapshot["emotion"] or "unknown",
                    focus_state=snapshot["focus_state"],
                    focus_score=snapshot["focus_score"],
                    distraction_count=snapshot["distraction_count"],
                    total_distraction_time=snapshot["total_distraction_time"],
                    total_monitored_time=snapshot["total_monitored_time"],
                )


        except Exception as exc:
            self._set_error(f"Monitoring error: {exc}")
        finally:
            should_release_camera = False
            with self._resource_lock:
                # stop_monitoring() may already have detached and released
                # this camera to interrupt a blocked read. Release it here
                # only when this worker still owns the shared reference.
                if camera is not None and self._camera is camera:
                    self._camera = None
                    should_release_camera = True
            if should_release_camera:
                try:
                    camera.release()
                except Exception:
                    pass
            self._set_preview_frame(None)

    def __enter__(self) -> "MonitoringService":
        self.start_monitoring()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.stop_monitoring()
