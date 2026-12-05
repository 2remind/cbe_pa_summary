import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from cbe_pa.errors import AppError
from cbe_pa.hwpx import HP, _t_text, read_hwpx
from cbe_pa.notice import parse_notice

FIXTURES = Path(__file__).parent / "fixtures"


def test_same_appointments_as_hwp(sample_appointments):
    assert parse_notice(read_hwpx(FIXTURES / "sample.hwpx")) == sample_appointments


def test_broken_hwpx(tmp_path):
    p = tmp_path / "x.hwpx"; p.write_bytes(b"not a zip")
    with pytest.raises(AppError) as e:
        read_hwpx(p)
    assert e.value.title == "한글 파일 확인"


def test_password_hwpx(tmp_path):
    p = tmp_path / "x.hwpx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("META-INF/manifest.xml",
                   '<odf:manifest xmlns:odf="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                   '<odf:file-entry odf:full-path="Contents/section0.xml"><odf:encryption-data/></odf:file-entry>'
                   '</odf:manifest>')
        z.writestr("Contents/section0.xml", bytes([0x8A, 0x01]) + b"encrypted")
    with pytest.raises(AppError) as e:
        read_hwpx(p)
    assert e.value.title == "한글 파일 확인" and "암호" in str(e.value)


def test_not_zip_hwpx_hints_drm(tmp_path):
    p = tmp_path / "x.hwpx"; p.write_bytes(b"DRMONE" + bytes(600))
    with pytest.raises(AppError) as e:
        read_hwpx(p)
    assert "보안" in str(e.value)


def test_tab_becomes_space():
    t = ET.fromstring(f'<hp:t xmlns:hp="{HP[1:-1]}">청주교육지원청<hp:tab/>행정국</hp:t>')
    assert _t_text(t) == "청주교육지원청 행정국"
