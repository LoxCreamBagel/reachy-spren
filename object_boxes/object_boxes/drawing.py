"""Draw labelled boxes onto frames. Pure functions, no model needed."""

from __future__ import annotations

import zlib
from collections.abc import Sequence

import cv2
import numpy as np

from .detection import Detection


def color_for(label: str) -> tuple[int, int, int]:
    """Stable BGR colour per class name."""
    h = zlib.crc32(label.encode()) & 0xFFFFFF
    hsv = np.uint8([[[h % 180, 200, 255]]])
    b, g, r = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0]
    return int(b), int(g), int(r)


def draw_boxes(frame_bgr: np.ndarray, detections: Sequence[Detection]) -> np.ndarray:
    """Return a copy of ``frame_bgr`` with a box and label per detection."""
    out = frame_bgr.copy()
    h, w = out.shape[:2]
    thickness = max(2, round(min(h, w) / 300))
    scale = max(0.5, min(h, w) / 900)
    for det in detections:
        x1, y1, x2, y2 = det.box
        color = color_for(det.label)
        cv2.rectangle(out, (x1, y1), (x2, y2), color, thickness)
        text = f"{det.label} {det.score:.0%}"
        (tw, th), baseline = cv2.getTextSize(
            text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness
        )
        # Put the label above the box, or inside it if there's no room.
        top = y1 - th - baseline - thickness
        if top < 0:
            top = y1
        cv2.rectangle(out, (x1, top), (x1 + tw + 6, top + th + baseline + 4), color, -1)
        cv2.putText(
            out,
            text,
            (x1 + 3, top + th + 1),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (0, 0, 0),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )
    return out
