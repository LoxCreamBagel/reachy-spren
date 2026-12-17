"""Background loop: grab frame -> detect -> draw -> publish latest result."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

import cv2

from .detection import Detection, Detector
from .drawing import draw_boxes
from .frames import FrameSource

log = logging.getLogger(__name__)


@dataclass
class Snapshot:
    jpeg: bytes | None = None
    detections: list[Detection] = field(default_factory=list)
    fps: float = 0.0
    status: str = "starting"


class DetectionPipeline:
    """Runs detection continuously and keeps only the newest annotated frame."""

    def __init__(self, source: FrameSource, detector: Detector) -> None:
        self._source = source
        self._detector = detector
        self._lock = threading.Lock()
        self._snapshot = Snapshot(status="running")
        self._frame_id = 0

    def snapshot(self) -> Snapshot:
        with self._lock:
            return self._snapshot

    def set_threshold(self, value: float) -> None:
        if hasattr(self._detector, "threshold"):
            self._detector.threshold = value

    def get_threshold(self) -> float | None:
        return getattr(self._detector, "threshold", None)

    def step(self) -> bool:
        """Process one frame. Returns False if no frame was available."""
        frame = self._source.read()
        if frame is None:
            return False
        t0 = time.perf_counter()
        detections = self._detector.detect(frame)
        annotated = draw_boxes(frame, detections)
        ok, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            return False
        dt = time.perf_counter() - t0
        with self._lock:
            self._frame_id += 1
            self._snapshot = Snapshot(
                jpeg=buf.tobytes(),
                detections=detections,
                fps=1.0 / dt if dt > 0 else 0.0,
                status="running",
            )
        return True

    def run(self, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            try:
                if not self.step():
                    with self._lock:
                        self._snapshot = Snapshot(status="waiting for camera frames")
                    time.sleep(0.2)
            except Exception:
                log.exception("Detection step failed")
                time.sleep(0.5)
