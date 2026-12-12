"""bench-sentinel: change point detection for noisy benchmark history."""
__version__ = "0.1.0"

from .analyze import analyze  # noqa: E402,F401
from .changepoint import Options, detect  # noqa: E402,F401
from .model import Point  # noqa: E402,F401
