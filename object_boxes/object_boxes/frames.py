"""Frame sources. Every source returns BGR uint8 frames (OpenCV order) or None."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

import numpy as np

log = logging.getLogger(__name__)


class FrameSource(Protocol):
    def read(self) -> np.ndarray | None: ...
    def close(self) -> None: ...


class RobotFrameSource:
    """The robot's (or the simulator's) camera through the SDK media manager.

    This is the path used on a real robot and on a normal desktop install of
    the simulator.
    """

    def __init__(self, reachy_mini) -> None:
        self._mini = reachy_mini

    def read(self) -> np.ndarray | None:
        return self._mini.media.get_frame()

    def close(self) -> None:
        pass


class ImageFileSource:
    """Serves one image file forever. For tests and demos with no camera."""

    def __init__(self, path: str | Path) -> None:
        import cv2

        img = cv2.imread(str(path))
        if img is None:
            raise FileNotFoundError(f"Could not read image: {path}")
        self._frame = img

    def read(self) -> np.ndarray | None:
        return self._frame.copy()

    def close(self) -> None:
        pass


class SimUdpTap:
    """Dev-only: listen to the simulator's raw video stream on UDP 5005.

    The MuJoCo simulator pushes its eye-camera as raw RTP video to
    127.0.0.1:5005, normally consumed by the daemon's media server. On a
    machine where that media server can't start (e.g. no WebRTC GStreamer
    plugin), this reads the stream directly. It can't coexist with a running
    media server, which owns the same port.
    """

    def __init__(self, width: int = 1280, height: int = 720, port: int = 5005) -> None:
        import gi

        gi.require_version("Gst", "1.0")
        gi.require_version("GstApp", "1.0")
        from gi.repository import Gst

        Gst.init(None)
        self._Gst = Gst
        self._pipeline = Gst.parse_launch(
            f"udpsrc port={port} caps=\"application/x-rtp,media=(string)video,"
            "clock-rate=(int)90000,encoding-name=(string)RAW,sampling=(string)RGB,"
            f"depth=(string)8,width=(string){width},height=(string){height},"
            'payload=(int)96" ! rtpvrawdepay ! videoconvert ! '
            "video/x-raw,format=BGR ! appsink name=sink max-buffers=1 drop=true"
        )
        self._sink = self._pipeline.get_by_name("sink")
        self._pipeline.set_state(Gst.State.PLAYING)

    def read(self) -> np.ndarray | None:
        sample = self._sink.emit("try-pull-sample", 1_000_000_000)
        if sample is None:
            return None
        s = sample.get_caps().get_structure(0)
        w, h = s.get_value("width"), s.get_value("height")
        buf = sample.get_buffer()
        ok, info = buf.map(self._Gst.MapFlags.READ)
        if not ok:
            return None
        try:
            return np.frombuffer(info.data, np.uint8).reshape(h, w, 3).copy()
        finally:
            buf.unmap(info)

    def close(self) -> None:
        self._pipeline.set_state(self._Gst.State.NULL)
