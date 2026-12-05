from pathlib import Path

import pytest

from cbe_pa.hwp5 import read_hwp5

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def sample_hwp() -> Path:
    return FIXTURES / "sample.hwp"


@pytest.fixture(scope="session")
def sample_blocks(sample_hwp):
    return read_hwp5(sample_hwp)
