import numpy as np
import pytest

from object_boxes.detection import Detection
from object_boxes.drawing import color_for, draw_boxes
from object_boxes.frames import ImageFileSource
from object_boxes.pipeline import DetectionPipeline


class FakeSource:
    def __init__(self, frame):
        self.frame = frame

    def read(self):
        return self.frame

    def close(self):
        pass


class FakeDetector:
    threshold = 0.5

    def detect(self, frame):
        return [Detection("apple", 0.91, (100, 100, 200, 180))]


def blank(h=240, w=320):
    return np.zeros((h, w, 3), np.uint8)


def test_draw_boxes_changes_pixels_only_near_box_and_keeps_input():
    frame = blank()
    out = draw_boxes(frame, [Detection("apple", 0.9, (100, 100, 200, 180))])
    assert out.shape == frame.shape
    assert frame.sum() == 0  # input untouched
    assert (out[100, 100:200] == color_for("apple")).all()  # top edge drawn
    assert out[0:50].sum() == 0  # nothing drawn far away


def test_draw_boxes_no_detections_is_identical():
    frame = blank()
    assert (draw_boxes(frame, []) == frame).all()


def test_label_at_top_edge_stays_in_frame():
    out = draw_boxes(blank(), [Detection("duck", 0.8, (10, 0, 100, 60))])
    assert out.shape == (240, 320, 3)


def test_color_is_stable_per_label():
    assert color_for("cup") == color_for("cup")
    assert color_for("cup") != color_for("apple")


def test_pipeline_publishes_annotated_jpeg_and_detections():
    pipe = DetectionPipeline(FakeSource(blank()), FakeDetector())
    assert pipe.step()
    snap = pipe.snapshot()
    assert snap.status == "running"
    assert snap.jpeg[:2] == b"\xff\xd8"  # JPEG magic
    assert [d.label for d in snap.detections] == ["apple"]


def test_pipeline_handles_missing_frame():
    pipe = DetectionPipeline(FakeSource(None), FakeDetector())
    assert pipe.step() is False


def test_image_file_source_missing_file():
    with pytest.raises(FileNotFoundError):
        ImageFileSource("/nonexistent.png")


def test_http_routes():
    from fastapi.testclient import TestClient

    from object_boxes.main import ObjectBoxes

    app = ObjectBoxes()
    client = TestClient(app.settings_app, base_url="http://localhost:8042", client=("127.0.0.1", 5000))
    assert client.get("/api/state").json()["status"].startswith("loading")
    assert client.get("/frame.jpg").status_code == 503
    assert client.post("/api/threshold", json={"threshold": 0.4}).status_code == 503

    app._pipeline = DetectionPipeline(FakeSource(blank()), FakeDetector())
    app._pipeline.step()
    state = client.get("/api/state").json()
    assert state["detections"][0]["label"] == "apple"
    assert client.get("/frame.jpg").headers["content-type"] == "image/jpeg"
    assert client.post("/api/threshold", json={"threshold": 0.3}).json() == {"threshold": 0.3}
    assert client.post("/api/threshold", json={"threshold": 5}).status_code == 422
