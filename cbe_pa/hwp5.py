"""한글 5.0(hwp) 파일을 직접 읽어 공통 문서 모델로 바꾼다."""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

import olefile

from .docmodel import Block, CellBuilder, Paragraph, TableBuilder, TextBoxBuilder, finish
from .errors import (HWP_BROKEN_MESSAGE, HWP_DRM_MESSAGE, HWP_FORMAT_MESSAGE, HWP_NOT_DOCUMENT_MESSAGE,
                     HWP_PASSWORD_MESSAGE, AppError)

SIGNATURE = b"HWP Document File"

TAG_PARA_TEXT = 0x43
TAG_CTRL_HEADER = 0x47
TAG_LIST_HEADER = 0x48
TAG_TABLE = 0x4D

# 2바이트(1글자)로 끝나는 제어 문자. 나머지 1~31은 16바이트 확장 제어.
_CHAR_CONTROLS = {0, 10, 13, 24, 25, 26, 27, 28, 29, 30, 31}
_TAB = 9

# FileHeader 속성: DRM 보안 문서(4), 공인인증서 암호화(8), 공인인증서 DRM 보안 문서(10)
_DRM_FLAGS = 1 << 4 | 1 << 8 | 1 << 10


def check_file_header(header: bytes) -> None:
    """FileHeader 스트림을 보고 읽을 수 없는 문서면 AppError."""
    if len(header) < 40 or not header.startswith(SIGNATURE):
        raise AppError("한글 파일 확인", HWP_FORMAT_MESSAGE)
    major = header[35]
    if major < 5:
        raise AppError("한글 파일 확인", HWP_FORMAT_MESSAGE)
    flags = struct.unpack_from("<I", header, 36)[0]
    if flags & 0b010:
        raise AppError("한글 파일 확인", HWP_PASSWORD_MESSAGE)
    if flags & 0b100:
        raise AppError("한글 파일 확인",
                       "배포용 문서는 읽을 수 없습니다.\n한글에서 일반 문서로 저장한 뒤 다시 넣어 주세요.")
    if flags & _DRM_FLAGS:
        raise AppError("한글 파일 확인", HWP_DRM_MESSAGE)


def _records(data: bytes):
    pos = 0
    while pos + 4 <= len(data):
        h = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        tag, level, size = h & 0x3FF, (h >> 10) & 0x3FF, (h >> 20) & 0xFFF
        if size == 0xFFF:
            size = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        yield tag, level, data[pos:pos + size]
        pos += size


def _para_text(b: bytes) -> str:
    out, i = [], 0
    while i + 1 < len(b):
        c = struct.unpack_from("<H", b, i)[0]
        if c < 32:
            if c in _CHAR_CONTROLS:
                if c in (10, 30, 31):
                    out.append(" ")
                i += 2
            else:
                if c == _TAB:
                    out.append(" ")
                i += 16
        else:
            out.append(chr(c))
            i += 2
    return "".join(out)


class _Ctx:
    """레벨로 소속을 판단하기 위한 컨트롤(표·글상자) 문맥."""

    def __init__(self, kind: str, level: int, builder):
        self.kind, self.level, self.builder = kind, level, builder
        self.cell: CellBuilder | None = None


def _parse_section(data: bytes, items: list) -> None:
    stack: list[_Ctx] = []
    for tag, level, body in _records(data):
        while stack and level <= stack[-1].level:
            stack.pop()
        ctx = stack[-1] if stack else None

        if tag == TAG_CTRL_HEADER:
            cid = body[:4][::-1]
            if cid == b"tbl ":
                tb = TableBuilder()
                stack.append(_Ctx("tbl", level, tb))
                _place(ctx, items, tb)
            elif cid == b"gso ":
                bx = TextBoxBuilder()
                stack.append(_Ctx("gso", level, bx))
                _place(ctx, items, bx)
        elif tag == TAG_TABLE and ctx and ctx.kind == "tbl" and level == ctx.level + 1:
            ctx.builder.rows, ctx.builder.cols = struct.unpack_from("<HH", body, 4)
        elif tag == TAG_LIST_HEADER and ctx and ctx.kind == "tbl" and level == ctx.level + 1:
            col, row, col_span, row_span = struct.unpack_from("<HHHH", body, 8)
            ctx.cell = CellBuilder(row, col, row_span, col_span)
            ctx.builder.cells.append(ctx.cell)
        elif tag == TAG_PARA_TEXT:
            text = _para_text(body)
            if ctx is None:
                if text.strip():
                    items.append(Paragraph(text.strip()))
            elif ctx.kind == "tbl":
                if ctx.cell is not None:
                    ctx.cell.paragraphs.append(text)
            else:
                ctx.builder.paragraphs.append(text)


def _place(parent: _Ctx | None, items: list, builder) -> None:
    """새 표·글상자를 본문 순서에 둔다. 표 셀이나 글상자 안에 든 것은 바깥 블록 목록에 넣지 않는다."""
    if parent is None:
        items.append(builder)


def _section_no(name: str) -> int:
    m = re.search(r"(\d+)$", name)
    return int(m.group(1)) if m else 0


def read_hwp5(path: Path) -> list[Block]:
    """hwp 파일 본문을 읽는 순서대로 블록 목록으로."""
    path = Path(path)
    try:
        is_ole = olefile.isOleFile(str(path))
    except OSError as e:
        raise AppError("한글 파일 확인", f"파일을 열 수 없습니다.\n{e}") from e
    if not is_ole:
        with open(path, "rb") as f:
            old_hwp = f.read(len(SIGNATURE)) == SIGNATURE   # 한글 97 이전 형식
        raise AppError("한글 파일 확인", HWP_FORMAT_MESSAGE if old_hwp else HWP_NOT_DOCUMENT_MESSAGE)
    try:
        with olefile.OleFileIO(str(path)) as ole:
            if not ole.exists("FileHeader"):
                raise AppError("한글 파일 확인", HWP_FORMAT_MESSAGE)
            header = ole.openstream("FileHeader").read()
            check_file_header(header)
            compressed = bool(struct.unpack_from("<I", header, 36)[0] & 1)
            sections = sorted((e for e in ole.listdir() if len(e) == 2 and e[0] == "BodyText"),
                              key=lambda e: _section_no(e[1]))
            items: list = []
            for entry in sections:
                raw = ole.openstream(entry).read()
                data = zlib.decompress(raw, -15) if compressed else raw
                _parse_section(data, items)
    except AppError:
        raise
    except (OSError, zlib.error, struct.error, ValueError) as e:
        raise AppError("한글 파일 확인", HWP_BROKEN_MESSAGE) from e
    return finish(items)
