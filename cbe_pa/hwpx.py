"""한글 hwpx(zip + XML) 파일을 읽어 공통 문서 모델로 바꾼다."""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from .docmodel import Block, Cell, Paragraph, Table, TextBox, join_paragraphs
from .errors import (HWP_BROKEN_MESSAGE, HWP_FORMAT_MESSAGE, HWP_NOT_DOCUMENT_MESSAGE, HWP_PASSWORD_MESSAGE,
                     AppError)

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
_SECTION = re.compile(r"^Contents/section(\d+)\.xml$")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _t_text(t: ET.Element) -> str:
    """hp:t 글자. 줄바꿈·탭은 공백, 그 밖의 제어 요소는 버린다(hwp5 읽기와 같게)."""
    out = [t.text or ""]
    for child in t:
        if _local(child.tag) in ("lineBreak", "tab"):
            out.append(" ")
        out.append(child.tail or "")
    return "".join(out)


def _scan(el: ET.Element, text: list[str], objects: list) -> None:
    """문단 안을 훑어 자기 글자와 그 안에 든 표·글상자를 문서 순서대로 모은다."""
    for child in el:
        name = _local(child.tag)
        if name == "t":
            text.append(_t_text(child))
        elif name == "tbl":
            objects.append(_table(child))
        elif name == "drawText":
            objects.append(TextBox(_sublist_text(child)))
        else:
            _scan(child, text, objects)


def _paragraph(p: ET.Element) -> tuple[str, list]:
    text: list[str] = []
    objects: list = []
    _scan(p, text, objects)
    return "".join(text), objects


def _sublist_text(el: ET.Element) -> str:
    """셀·글상자 안 문단들의 글자를 공백 하나로 잇는다. 그 안에 든 표·글상자는 버린다."""
    sub = el.find(f"{HP}subList")
    paras = [] if sub is None else [_paragraph(p)[0] for p in sub.findall(f"{HP}p")]
    return join_paragraphs(paras)


def _table(tbl: ET.Element) -> Table:
    cells: list[Cell] = []
    for tr in tbl.findall(f"{HP}tr"):
        for tc in tr.findall(f"{HP}tc"):
            addr = tc.find(f"{HP}cellAddr")
            span = tc.find(f"{HP}cellSpan")
            cells.append(Cell(int(addr.get("rowAddr")), int(addr.get("colAddr")),
                              int(span.get("rowSpan", "1")), int(span.get("colSpan", "1")),
                              _sublist_text(tc)))
    return Table(int(tbl.get("rowCnt", "0")), int(tbl.get("colCnt", "0")), tuple(cells))


def _section_blocks(root: ET.Element) -> list[Block]:
    out: list[Block] = []
    for p in root.findall(f"{HP}p"):
        text, objects = _paragraph(p)
        if text.strip():
            out.append(Paragraph(text.strip()))
        for o in objects:
            if isinstance(o, TextBox) and not o.text:
                continue
            out.append(o)
    return out


def read_hwpx(path: Path) -> list[Block]:
    """hwpx 파일 본문을 읽는 순서대로 블록 목록으로."""
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as z:
            if "META-INF/manifest.xml" in z.namelist() and b"encryption-data" in z.read("META-INF/manifest.xml"):
                raise AppError("한글 파일 확인", HWP_PASSWORD_MESSAGE)
            sections = sorted(((int(m.group(1)), n) for n in z.namelist() if (m := _SECTION.match(n))))
            if not sections:
                raise AppError("한글 파일 확인", HWP_FORMAT_MESSAGE)
            out: list[Block] = []
            for _, name in sections:
                out.extend(_section_blocks(ET.fromstring(z.read(name))))
    except AppError:
        raise
    except zipfile.BadZipFile as e:
        raise AppError("한글 파일 확인", HWP_NOT_DOCUMENT_MESSAGE) from e
    except OSError as e:
        raise AppError("한글 파일 확인", f"파일을 열 수 없습니다.\n{e}") from e
    except (ET.ParseError, ValueError, AttributeError, KeyError) as e:
        raise AppError("한글 파일 확인", HWP_BROKEN_MESSAGE) from e
    return out
