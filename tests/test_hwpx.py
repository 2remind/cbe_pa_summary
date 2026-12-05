from pathlib import Path

import pytest

from cbe_pa.errors import AppError
from cbe_pa.hwpx import read_hwpx
from cbe_pa.notice import parse_notice

FIXTURES = Path(__file__).parent / "fixtures"


def test_same_appointments_as_hwp(sample_appointments):
    assert parse_notice(read_hwpx(FIXTURES / "sample.hwpx")) == sample_appointments


def test_broken_hwpx(tmp_path):
    p = tmp_path / "x.hwpx"; p.write_bytes(b"not a zip")
    with pytest.raises(AppError) as e:
        read_hwpx(p)
    assert e.value.title == "한글 파일 확인"
