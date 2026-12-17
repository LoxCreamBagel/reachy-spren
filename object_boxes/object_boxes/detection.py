"""Detection types and the swappable detector interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class Detection:
    """One detected object. Box is (x1, y1, x2, y2) in pixel coordinates."""

    label: str
    score: float
    box: tuple[int, int, int, int]


class Detector(Protocol):
    """Anything that turns a BGR frame into detections."""

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]: ...


class RTDetrDetector:
    """RT-DETR (Apache-2.0) via Hugging Face transformers, 80 COCO classes.

    ``model_id`` defaults to the smallest variant, which is the one most
    likely to keep up on a laptop CPU. Weights are downloaded from the
    Hugging Face Hub on first use and cached.
    """

    def __init__(
        self,
        model_id: str = "PekingU/rtdetr_r18vd",
        threshold: float = 0.5,
        device: str | None = None,
    ) -> None:
        import torch
        from transformers import AutoImageProcessor, AutoModelForObjectDetection

        self.threshold = threshold
        self._torch = torch
        self._device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._processor = AutoImageProcessor.from_pretrained(model_id)
        self._model = (
            AutoModelForObjectDetection.from_pretrained(model_id)
            .to(self._device)
            .eval()
        )
        self._id2label = self._model.config.id2label

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]:
        from PIL import Image

        h, w = frame_bgr.shape[:2]
        image = Image.fromarray(frame_bgr[:, :, ::-1])  # BGR -> RGB
        inputs = self._processor(images=image, return_tensors="pt").to(self._device)
        with self._torch.no_grad():
            outputs = self._model(**inputs)
        result = self._processor.post_process_object_detection(
            outputs, target_sizes=[(h, w)], threshold=self.threshold
        )[0]
        detections = []
        for score, label_id, box in zip(
            result["scores"], result["labels"], result["boxes"]
        ):
            x1, y1, x2, y2 = (int(round(v)) for v in box.tolist())
            detections.append(
                Detection(
                    label=self._id2label[int(label_id)],
                    score=float(score),
                    box=(max(0, x1), max(0, y1), min(w - 1, x2), min(h - 1, y2)),
                )
            )
        return detections
