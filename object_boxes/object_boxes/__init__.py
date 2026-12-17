# torch must be imported before GStreamer's `gi` (loaded by reachy_mini):
# in the other order the process aborts (SIGABRT) once the model runs.
import torch  # noqa: F401
