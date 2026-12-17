# Plan: Object-detection overlay app for Reachy Mini

## My understanding
An app that takes Reachy Mini's camera view, detects objects, and draws a labelled box around each one. You have no robot, so everything is developed and tested against the simulator.

## Important constraint
The official guide says **the simulator can't test camera features** (platform table: Simulation -> Camera "N/A"). I haven't yet confirmed whether the MuJoCo sim in `reachy-mini` 1.15.x serves camera frames (`examples/hello.py` has a `basic_camera()` stub I'll try first). Two outcomes:

- **Sim gives frames:** use them directly. The `--scene minimal` scene has an apple, croissant and duck, which makes good detection targets.
- **Sim gives no frames:** the app takes frames from a pluggable source (sim, webcam, image/video file), and I test with sample images. Real-robot camera use is then untested until you have hardware, and I'll say so plainly.

## Approach
1. **Flavour: Python app** (not the default JS app). Reason: detection needs on-machine compute, and it must run against the local sim daemon. The JS flavour needs a real robot over WebRTC, which you don't have. Created with `reachy-mini-app-assistant create`, never by hand.
2. **Structure** (small, testable pieces):
   - `FrameSource`: sim/robot camera, plus file/webcam fallback.
   - `Detector`: wraps a pretrained model (see Q2) and returns `(label, confidence, box)`.
   - `draw_boxes(frame, detections)`: pure function, unit-tested.
   - Web UI in `static/`: live annotated view in the browser (served by the app).
3. **Tests:** unit tests for `draw_boxes` and the detector on sample images, plus a smoke test against `reachy-mini-daemon --sim`.
4. **Later (optional):** head tracking toward a chosen object via `set_target`.

## Questions (please answer inline)
1. **Display:** where should the boxes appear?
   - [ ] Web page served by the app (recommended; works headless)
   - [ ] OpenCV desktop window
   Answer:
2. **Detector:** which model?
   - [ ] YOLO (Ultralytics), fast, 80 common classes (recommended). Note: AGPL license.
   - [ ] A permissively licensed model (e.g. RT-DETR / torchvision)
   - [ ] Open-vocabulary (type what to find), heavier
   Answer:
3. **Publish** to Hugging Face with `--publish` (guide default; needs `hf auth login`), or keep it local-only?
   Answer:
4. **Extras:** should the robot move (look at / follow objects), or only draw boxes?
   Answer:
5. **Sim visibility:** can you view the MuJoCo window on your own machine, or should I rely on the browser view only?
   Answer:

## Decisions (answered in chat)
1. Display: web page. 2. Detector: RT-DETR (`PekingU/rtdetr_r18vd`, Apache-2.0). 3. Local-only, maybe Hugging Face later. 4. Boxes only, robot never moves. 5. User views the sim on their own machine.

## Status
Built and verified against the simulator (see agents.local.md). Known limits: ~4 s/frame on this 4-core CPU; the model mislabels sim objects (duck -> banana, croissant often missed).
