"""Object Boxes: draws a labelled box around every object Reachy Mini sees.

The app only watches. It never moves the robot.
"""

from __future__ import annotations

import logging
import os
import threading
import time

from fastapi import HTTPException
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from reachy_mini import ReachyMini, ReachyMiniApp

from .detection import Detector, RTDetrDetector
from .frames import FrameSource, ImageFileSource, RobotFrameSource, SimUdpTap
from .pipeline import DetectionPipeline, Snapshot

log = logging.getLogger(__name__)

MODEL_ID = os.environ.get("OBJECT_BOXES_MODEL", "PekingU/rtdetr_r18vd")


def make_source(reachy_mini: ReachyMini) -> FrameSource:
    """Pick the frame source from OBJECT_BOXES_SOURCE (default: the robot)."""
    spec = os.environ.get("OBJECT_BOXES_SOURCE", "robot")
    if spec == "robot":
        return RobotFrameSource(reachy_mini)
    if spec == "sim-udp":
        return SimUdpTap()
    if spec.startswith("image:"):
        return ImageFileSource(spec.removeprefix("image:"))
    raise ValueError(f"Unknown OBJECT_BOXES_SOURCE: {spec!r}")


class ThresholdBody(BaseModel):
    threshold: float = Field(ge=0.05, le=0.95)


class ObjectBoxes(ReachyMiniApp):
    custom_app_url: str | None = "http://0.0.0.0:8042"
    # The robot camera goes through the SDK media manager. The dev-only frame
    # sources read frames themselves, so skip the SDK's media setup for them.
    request_media_backend: str | None = (
        None if os.environ.get("OBJECT_BOXES_SOURCE", "robot") == "robot" else "no_media"
    )

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._pipeline: DetectionPipeline | None = None
        self._status = "loading model"
        self._register_routes()

    def _snapshot(self) -> Snapshot:
        if self._pipeline is None:
            return Snapshot(status=self._status)
        return self._pipeline.snapshot()

    def _register_routes(self) -> None:
        app = self.settings_app

        @app.get("/api/state")
        def state():
            snap = self._snapshot()
            return JSONResponse(
                {
                    "status": snap.status,
                    "fps": round(snap.fps, 1),
                    "threshold": self._pipeline.get_threshold() if self._pipeline else None,
                    "detections": [
                        {"label": d.label, "score": round(d.score, 3), "box": d.box}
                        for d in snap.detections
                    ],
                }
            )

        @app.post("/api/threshold")
        def set_threshold(body: ThresholdBody):
            if self._pipeline is None:
                raise HTTPException(503, "Detector is still loading")
            self._pipeline.set_threshold(body.threshold)
            return {"threshold": body.threshold}

        @app.get("/frame.jpg")
        def frame():
            jpeg = self._snapshot().jpeg
            if jpeg is None:
                raise HTTPException(503, "No frame yet")
            return Response(jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

        @app.get("/stream")
        def stream():
            def gen():
                last = None
                while not self._stop_requested():
                    jpeg = self._snapshot().jpeg
                    if jpeg is not None and jpeg is not last:
                        last = jpeg
                        yield (
                            b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
                        )
                    time.sleep(0.03)

            return StreamingResponse(
                gen(), media_type="multipart/x-mixed-replace; boundary=frame"
            )

    def _stop_requested(self) -> bool:
        ev = getattr(self, "_stop_event", None)
        return ev is not None and ev.is_set()

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        self._stop_event = stop_event
        source = make_source(reachy_mini)
        try:
            self._status = "loading model (first run downloads weights)"
            detector: Detector = RTDetrDetector(MODEL_ID)
            self._pipeline = DetectionPipeline(source, detector)
            self._pipeline.run(stop_event)
        finally:
            source.close()


if __name__ == "__main__":
    app = ObjectBoxes()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
