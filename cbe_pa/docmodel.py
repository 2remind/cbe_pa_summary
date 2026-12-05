"""hwp·hwpx 공통 문서 모델: 문단, 글상자, 표."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Paragraph:
    text: str


@dataclass(frozen=True)
class TextBox:
    text: str


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    row_span: int
    col_span: int
    text: str


@dataclass(frozen=True)
class Table:
    rows: int
    cols: int
    cells: tuple[Cell, ...]

    def cell_at(self, row: int, col: int) -> Cell | None:
        """(row, col)을 덮는 셀. 병합된 범위 안이면 병합 셀 자체를 돌려준다."""
        for c in self.cells:
            if c.row <= row < c.row + c.row_span and c.col <= col < c.col + c.col_span:
                return c
        return None


Block = Paragraph | TextBox | Table


def join_paragraphs(paragraphs: list[str]) -> str:
    """셀·글상자 안 여러 문단을 공백 하나로 잇는다."""
    return " ".join(p.strip() for p in paragraphs if p.strip())


class CellBuilder:
    def __init__(self, row: int, col: int, row_span: int, col_span: int):
        self.row, self.col, self.row_span, self.col_span = row, col, row_span, col_span
        self.paragraphs: list[str] = []

    def build(self) -> Cell:
        return Cell(self.row, self.col, self.row_span, self.col_span, join_paragraphs(self.paragraphs))


class TableBuilder:
    def __init__(self, rows: int = 0, cols: int = 0):
        self.rows, self.cols = rows, cols
        self.cells: list[CellBuilder] = []

    def build(self) -> Table:
        return Table(self.rows, self.cols, tuple(c.build() for c in self.cells))


class TextBoxBuilder:
    def __init__(self):
        self.paragraphs: list[str] = []

    def build(self) -> TextBox:
        return TextBox(join_paragraphs(self.paragraphs))


def finish(items: list) -> list[Block]:
    """빌더가 섞인 목록을 완성된 블록 목록으로. 빈 글상자는 버린다."""
    out: list[Block] = []
    for it in items:
        b = it.build() if hasattr(it, "build") else it
        if isinstance(b, TextBox) and not b.text:
            continue
        out.append(b)
    return out
