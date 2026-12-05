import pytest

from cbe_pa.docmodel import Paragraph, Table, TextBox
from cbe_pa.errors import AppError
import struct

from cbe_pa.hwp5 import _para_text, check_file_header, read_hwp5


def test_counts(sample_blocks):
    tables = [b for b in sample_blocks if isinstance(b, Table)]
    boxes = [b for b in sample_blocks if isinstance(b, TextBox)]
    headings = [b for b in sample_blocks if isinstance(b, Paragraph) and b.text.startswith("□")]
    assert len(tables) == 46 and len(boxes) == 46
    assert [h.text for h in headings] == ["□ 5급 이상", "□ 6급", "□ 7급 이하", "□ 연구사",
                                         "□ 지방전문경력관", "□ 임기제", "□ 별정직"]
    data_rows = sum(t.rows - 2 for t in tables)
    assert data_rows == 107


def test_first_table_structure(sample_blocks):
    t = next(b for b in sample_blocks if isinstance(b, Table))
    assert (t.rows, t.cols) == (10, 9)
    assert t.cell_at(0, 2).text == "임용사항" and t.cell_at(0, 2).col_span == 3
    assert t.cell_at(0, 4) is t.cell_at(0, 2)          # 병합 범위
    assert t.cell_at(2, 2).text == "지방 부이사관"        # 셀 안 여러 문단은 공백 하나로
    assert t.cell_at(6, 8).text == "2025.01.01. (2025.03.01. 교육파견예정)"


def test_textbox_precedes_its_table(sample_blocks):
    i = next(i for i, b in enumerate(sample_blocks) if isinstance(b, Table))
    prev_box = [b for b in sample_blocks[:i] if isinstance(b, TextBox)][-1]
    assert prev_box.text == "승진"


def test_korean_path(sample_hwp, tmp_path):
    p = tmp_path / "인사 발령 (비식별화).hwp"
    p.write_bytes(sample_hwp.read_bytes())
    assert len(read_hwp5(p)) == len(read_hwp5(sample_hwp))


@pytest.mark.parametrize("flags,word", [(0b011, "암호"), (0b101, "배포용"),
                                        (0b1_0001, "보안"), (1 << 8 | 1, "보안"), (1 << 10 | 1, "보안")])
def test_protected_documents(flags, word):
    header = b"HWP Document File".ljust(32, b"\0") + bytes([0, 1, 1, 5]) + flags.to_bytes(4, "little")
    with pytest.raises(AppError) as e:
        check_file_header(header.ljust(256, b"\0"))
    assert e.value.title == "한글 파일 확인" and word in str(e.value)


def test_not_ole_file(tmp_path):
    p = tmp_path / "x.hwp"; p.write_bytes(b"HWP Document File V3.00")
    with pytest.raises(AppError) as e:
        read_hwp5(p)
    assert "5.0" in str(e.value)


def test_drm_wrapped_file_hint(tmp_path):
    p = tmp_path / "x.hwp"; p.write_bytes(b"DRMONE" + bytes(600))
    with pytest.raises(AppError) as e:
        read_hwp5(p)
    assert "5.0" in str(e.value) and "보안" in str(e.value)


def test_tab_becomes_space():
    tab = struct.pack("<H", 9) + bytes(14)
    assert _para_text("청주교육지원청".encode("utf-16le") + tab + "행정국".encode("utf-16le")) == "청주교육지원청 행정국"
