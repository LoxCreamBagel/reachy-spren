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
