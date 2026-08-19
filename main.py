"""Vercel entrypoint. Exposes the FastAPI app from the src/ layout so Vercel's
zero-config Python detection finds it; local dev keeps using `medsec serve`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from medsec.api import app  # noqa: F401
