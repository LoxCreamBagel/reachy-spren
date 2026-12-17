# Reachy Mini Local Configuration

## Setup Status
Environment: repo already set up with uv (`pyproject.toml`, `reachy-mini[mujoco]`). Resource clones NOT done (not needed yet).

## User Environment
- Robot type: None (simulation only: `reachy-mini-daemon --sim`)
- Python env tool: uv, Python 3.12
- Sessions run in a cloud container (Linux, headless): the MuJoCo GUI window can't be shown here.

## Notes for Future Sessions
- Goal: app that draws boxes around detected objects in Reachy's camera view.
- Per AGENTS.md, the simulator can't test camera features, so the detector must work on any frame source (sim, file, webcam).
- plan.md holds open questions; wait for answers before coding.

## Dev findings (object_boxes app)
- Sim DOES have a camera (MuJoCo `eye_camera`, 1280x720) but it only renders when the daemon is NOT `--headless`. In this container: `xvfb-run -a env LIBGL_ALWAYS_SOFTWARE=1 reachy-mini-daemon --sim --scene minimal`.
- Daemon's media server can't start here (no GStreamer `webrtcsink`), so `media.get_frame()` returns nothing. Dev fallback: `OBJECT_BOXES_SOURCE=sim-udp` reads the sim's UDP:5005 video directly. On a normal desktop install use the default (`robot`).
- Import `torch` BEFORE `gi`/GStreamer or the process aborts (handled in `object_boxes/__init__.py`).
- Apt packages needed to build: libgirepository1.0-dev libcairo2-dev pkg-config gstreamer dev pkgs.
- Hugging Face weights need hosts: huggingface.co, cas-server.xethub.hf.co, us.aws.cdn.hf.co (allowed in env "reachy-spren").
- Run app: `cd object_boxes && OBJECT_BOXES_SOURCE=sim-udp ../.venv/bin/python -m object_boxes.main` -> http://localhost:8042
- Tests: `PYTHONPATH=object_boxes .venv/bin/python -m pytest object_boxes/tests`
