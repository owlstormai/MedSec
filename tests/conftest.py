import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from medsec.config import load_config
from medsec.pipeline import Pipeline

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def pipeline():
    cfg = load_config()
    cfg["provider"] = "offline"   # tests never touch the network
    return Pipeline(FIXTURES / "corpus", cfg)
